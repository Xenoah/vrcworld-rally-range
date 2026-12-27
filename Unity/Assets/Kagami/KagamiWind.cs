using System;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;

// CP08. The wind keeps one of sixteen directions for 90 s. The direction follows from the shared clock,
// so it is the same for everybody and needs no network traffic. It never pushes the visitor.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiWind : KagamiPart
{
    public KagamiDial arrow;
    public Transform needle;
    public Transform vane;
    public Transform cups;
    public Transform speedNeedle;
    public Transform[] flags;
    public GameObject upwind;
    public float deskYaw;
    public AudioSource voice;
    public AudioClip chime;
    [NonSerialized] public Vector2 flow = new Vector2(.75f, .25f);
    [NonSerialized] public float from;
    [NonSerialized] public float speed;
    [NonSerialized] public bool ok;
    private bool settled;
    private float toward;
    private float clock;
    private Quaternion needleRest;
    private Quaternion vaneRest;
    private Quaternion cupsRest;
    private Quaternion speedRest;
    private Quaternion[] flagRest;
    private float vaneYaw;
    private float[] flagYaw;
    private float shown;
    private float spin;
    private float together;

    protected override void Begin()
    {
        needleRest = needle.localRotation;
        vaneRest = vane.localRotation;
        cupsRest = cups.localRotation;
        speedRest = speedNeedle.localRotation;
        vaneYaw = vane.parent.eulerAngles.y;
        flagRest = new Quaternion[flags.Length];
        flagYaw = new float[flags.Length];
        for (int i = 0; i < flags.Length; i++)
        {
            flagRest[i] = flags[i].localRotation;
            flagYaw[i] = flags[i].parent.eulerAngles.y;
        }
        Blow();
    }

    // integer hash -> 0..1, the same on every machine
    private float Chance(int n)
    {
        int x = (n * 668265261) ^ 374761393;
        x = (x ^ ((x >> 15) & 0x1FFFF)) * 739982445;
        x = (x ^ ((x >> 12) & 0xFFFFF)) * 695872825;
        x = x ^ ((x >> 15) & 0x1FFFF);
        float f = x / 4294967296f;
        return f < 0f ? f + 1f : f;
    }

    private float Bearing(int n) { return Mathf.Floor(Chance(n) * 16f) * 22.5f; }

    // called by KagamiAir a few times per second, wherever the visitor is
    public void Blow()
    {
        double now = Networking.GetServerTimeInSeconds();
        double slot = Math.Floor(now / 90.0);
        int k = (int)slot;
        clock = (float)(now - slot * 90.0);
        float f = Mathf.Clamp01(clock / 8f);
        float before = Bearing(k - 1);
        from = Bearing(k);
        settled = f >= 1f;
        float a = before + Mathf.DeltaAngle(before, from) * f * f * (3f - 2f * f);
        speed = 4.6f + 5f * (Chance(k * 7 + 3) * f + Chance(k * 7 - 4) * (1f - f)) + .9f * Mathf.Sin(clock * .9f) + .5f * Mathf.Sin(clock * 2.3f);
        toward = a + 180f;
        float r = toward * Mathf.Deg2Rad;
        flow = new Vector2(Mathf.Sin(r), Mathf.Cos(r)) * (.35f + speed / 14f);
    }

    protected override void Step()
    {
        Blow();
        float point = arrow.value * 22.5f;
        bool hit = settled && Mathf.Abs(Mathf.DeltaAngle(point, from)) < 1f;
        if (hit && !ok && !snap) voice.PlayOneShot(chime);
        ok = hit;
        Show(upwind, hit);
        shown = snap ? point : shown + Mathf.DeltaAngle(shown, point) * (1f - Mathf.Exp(-dt * 8f));
        needle.localRotation = needleRest * Quaternion.AngleAxis(shown - deskYaw, Vector3.up);
        vane.localRotation = vaneRest * Quaternion.AngleAxis(toward + 7f * Mathf.Sin(clock * 1.1f) * Mathf.Sin(clock * .37f) - vaneYaw, Vector3.up);
        spin = Mathf.Repeat(spin + dt * speed * 62f, 360f);
        cups.localRotation = cupsRest * Quaternion.AngleAxis(spin, Vector3.up);
        Needle(speedNeedle, speedRest, speed / 20f);
        together = Ease(together, hit ? 1f : 0f, 1.2f);
        for (int i = 0; i < flags.Length; i++)
        {
            float loose = 34f * Mathf.Sin(clock * (.5f + i * .13f) + i * 2.1f) + (i % 2 == 1 ? 18f : -18f);
            float a = toward + (1f - together) * loose + together * 3f * Mathf.Sin(clock * 1.7f + i);
            flags[i].localRotation = flagRest[i] * Quaternion.AngleAxis(a - flagYaw[i], Vector3.up);
        }
    }
}
