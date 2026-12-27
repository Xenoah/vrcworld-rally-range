using System;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.Persistence;

// Air, sound and personal comfort. Nothing here is synced: snow, ambience and distance are each visitor's own.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiAir : UdonSharpBehaviour
{
    [Header("Exhibits that colour the light")]
    public KagamiHydro hydro;
    public KagamiIce ice;
    public KagamiStars stars;
    public KagamiWind wind;
    public KagamiLog log;

    [Header("Personal settings: 0 none, 1 half, 2 all")]
    public GameObject[] snowLabels;
    public GameObject[] ambienceLabels;
    public GameObject[] distanceLabels;
    public GameObject[] extras;           // small plants, hidden on the light setting
    public int snow = 1;
    public int ambience = 2;
    public int distance = 2;

    [Header("Trail, one point every 10 m")]
    public Vector3[] route;
    public int[] surfaceFrom;             // index into route
    public int[] surfaceKind;             // 0 wood, 1 gravel, 2 snow, 3 metal, 4 stone
    public int[] rests;                   // stations with 6 dB less ambience

    [Header("Sound")]
    public AudioSource[] beds;
    public float[] bedLevels;             // beds x 33 stations
    public AudioSource[] spots;
    public float[] spotLevels;
    public AudioSource steps;
    public AudioClip[] stepClips;         // kinds x 3
    public LayerMask ground;

    private int idTime;
    private int idState;
    private int idWind;
    private int idFar;
    private float clock;
    private float snowNow;
    private float farNow = 1f;
    private Vector2 windNow;
    private int at;
    private float level;
    private Vector3 before;
    private float walked;
    private int lastStep;
    private bool restored;
    private const string KeySnow = "kagami_set_snow";
    private const string KeyAmbience = "kagami_set_ambience";
    private const string KeyDistance = "kagami_set_distance";

    private void Start()
    {
        idTime = VRCShader.PropertyToID("_Udon_KTime");
        idState = VRCShader.PropertyToID("_Udon_KState");
        idWind = VRCShader.PropertyToID("_Udon_KWind");
        idFar = VRCShader.PropertyToID("_Udon_KFar");
        clock = Now();
        snowNow = snow * .5f;
        windNow = wind.flow;
        VRCPlayerApi p = Networking.LocalPlayer;
        if (Utilities.IsValid(p))
        {
            p.SetWalkSpeed(2f);
            p.SetStrafeSpeed(2f);
            p.SetRunSpeed(4f);
            p.SetJumpImpulse(3f);
            before = p.GetPosition();
        }
        Labels();
        Listen();
        Breeze();
    }

    private float Now()
    {
        double t = Networking.GetServerTimeInSeconds();
        return (float)(t - Math.Floor(t / 7200.0) * 7200.0);
    }

    // ---- settings
    public override void OnPlayerRestored(VRCPlayerApi player)
    {
        if (!player.isLocal || restored) return;
        restored = true;
        int v;
        if (PlayerData.TryGetInt(player, KeySnow, out v)) snow = Mathf.Clamp(v, 0, 2);
        if (PlayerData.TryGetInt(player, KeyAmbience, out v)) ambience = Mathf.Clamp(v, 0, 2);
        if (PlayerData.TryGetInt(player, KeyDistance, out v)) distance = Mathf.Clamp(v, 0, 2);
        Labels();
    }

    public void NextSnow() { snow = (snow + 1) % 3; Keep(KeySnow, snow); }
    public void NextAmbience() { ambience = (ambience + 1) % 3; Keep(KeyAmbience, ambience); }
    public void NextDistance() { distance = (distance + 1) % 3; Keep(KeyDistance, distance); }

    private void Keep(string key, int v)
    {
        if (restored) PlayerData.SetInt(key, v);
        Labels();
    }

    private void Labels()
    {
        for (int i = 0; i < 3; i++)
        {
            snowLabels[i].SetActive(i == snow);
            ambienceLabels[i].SetActive(i == ambience);
            distanceLabels[i].SetActive(i == distance);
        }
        for (int i = 0; i < extras.Length; i++) extras[i].SetActive(distance > 0);
        farNow = distance == 0 ? 1.7f : distance == 1 ? 1.15f : 1f;
    }

    // ---- light and wind for the shaders
    private void Update()
    {
        float dt = Time.deltaTime;
        clock += dt;
        snowNow = Mathf.MoveTowards(snowNow, snow * .5f, dt * .6f);
        windNow = Vector2.Lerp(windNow, wind.flow, 1f - Mathf.Exp(-dt * 1.5f));
        VRCShader.SetGlobalFloat(idTime, clock);
        VRCShader.SetGlobalVector(idState, new Vector4(hydro.glow, stars.dark, ice.at, snowNow));
        VRCShader.SetGlobalVector(idWind, new Vector4(windNow.x, windNow.y, 0f, 0f));
        VRCShader.SetGlobalFloat(idFar, farNow);
    }

    public void Breeze()
    {
        wind.Blow();
        float t = Now();
        if (Mathf.Abs(t - clock) > .5f) clock = t;
        SendCustomEventDelayedSeconds(nameof(Breeze), .5f);
    }

    // ---- ambience and footsteps, ten times per second
    public void Listen()
    {
        SendCustomEventDelayedSeconds(nameof(Listen), .1f);
        VRCPlayerApi p = Networking.LocalPlayer;
        if (!Utilities.IsValid(p)) return;
        Vector3 here = p.GetPosition();
        Find(here);

        float s = at / 75f;
        int k = Mathf.Min(31, Mathf.FloorToInt(s));
        float a = s - k;
        float want = ambience * .5f;
        for (int i = 0; i < rests.Length; i++)
            if (Mathf.Abs(at - rests[i] * 75) < 2) want *= .5f;
        if (log.riding) want *= .45f;
        level = Mathf.MoveTowards(level, want, .06f);
        int n = beds.Length;
        for (int i = 0; i < n; i++)
            beds[i].volume = Mathf.Lerp(bedLevels[i * 33 + k], bedLevels[i * 33 + k + 1], a) * .5f * level;
        for (int i = 0; i < spots.Length; i++) spots[i].volume = spotLevels[i] * .8f * level;

        Vector3 d = here - before;
        before = here;
        d.y = 0f;
        float m = d.magnitude;
        if (m > 2f || log.riding || !p.IsPlayerGrounded()) return;
        walked += m;
        if (walked < (m > .3f ? 1.15f : .78f)) return;
        walked = 0f;
        lastStep = (lastStep + 1 + UnityEngine.Random.Range(0, 2)) % 3;
        steps.transform.position = here;
        steps.PlayOneShot(stepClips[Underfoot(here) * 3 + lastStep]);
    }

    // nearest trail point: a short local search, a full one only after a teleport
    private void Find(Vector3 here)
    {
        float best = (route[at] - here).sqrMagnitude;
        if (best > 90000f)
        {
            int guess = Mathf.Clamp(log.current * 75, 0, route.Length - 1);
            float g = (route[guess] - here).sqrMagnitude;
            if (g < best) { at = guess; best = g; }
        }
        for (int turn = 0; turn < 40; turn++)
        {
            int was = at;
            if (at + 1 < route.Length)
            {
                float d = (route[at + 1] - here).sqrMagnitude;
                if (d < best) { best = d; at++; continue; }
            }
            if (at > 0)
            {
                float d = (route[at - 1] - here).sqrMagnitude;
                if (d < best) { best = d; at--; }
            }
            if (was == at) return;
        }
    }

    // buildings carry the name of their floor in the physic material, the trail has a table
    private int Underfoot(Vector3 here)
    {
        RaycastHit hit;
        if (Physics.Raycast(here + Vector3.up * .4f, Vector3.down, out hit, 1.2f, ground, QueryTriggerInteraction.Ignore))
        {
            PhysicMaterial m = hit.collider.sharedMaterial;
            if (m != null)
            {
                string n = m.name;
                if (n == "Wood") return 0;
                if (n == "Gravel") return 1;
                if (n == "Snow") return 2;
                if (n == "Metal") return 3;
                if (n == "Stone") return 4;
            }
        }
        int kind = 1;
        for (int i = 0; i < surfaceFrom.Length; i++)
            if (at >= surfaceFrom[i]) kind = surfaceKind[i];
        return kind;
    }
}
