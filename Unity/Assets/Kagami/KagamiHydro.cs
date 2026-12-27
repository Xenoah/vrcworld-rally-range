using System;
using UnityEngine;
using UdonSharp;

// CP04, behind the falls. P = 1000 x 9.81 x Q x 5 m x 0.60, 25 W for each bridge lamp.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiHydro : KagamiPart
{
    public KagamiDial gate;
    public KagamiDial load;
    public KagamiDial cover;
    public Transform wheel;
    public Transform sluice;
    public Transform lid;
    public Transform[] needles;
    public GameObject[] lamps;
    public GameObject[] jets;
    public GameObject[] gateLeds;
    public GameObject permitLed;
    public GameObject[] loadLeds;
    public AudioSource rumble;
    [NonSerialized] public float glow;   // 0..3 lamps, read by KagamiAir for the light on the bridge
    [NonSerialized] public float watts;
    [NonSerialized] public int lit;
    private Quaternion[] needleRest;
    private Quaternion wheelRest;
    private Quaternion lidRest;
    private Vector3 sluiceAt;
    private float turn;
    private float speed;
    private float lift;
    private float open;
    private float flow;
    private float power;
    private float missing;
    private float warm;

    protected override void Begin()
    {
        needleRest = new Quaternion[needles.Length];
        for (int i = 0; i < needles.Length; i++) needleRest[i] = needles[i].localRotation;
        wheelRest = wheel.localRotation;
        lidRest = lid.localRotation;
        sluiceAt = sluice.localPosition;
    }

    protected override void Step()
    {
        int g = gate.value;
        watts = 29.43f * g;
        lit = Mathf.Min(load.value, Mathf.FloorToInt(watts / 25f));
        float want = g / 3f;
        speed = Ease(speed, want, want > speed ? .9f : .45f);
        turn = Mathf.Repeat(turn + dt * speed * 95f, 360f);
        wheel.localRotation = wheelRest * Quaternion.AngleAxis(turn, Vector3.forward);
        rumble.volume = Mathf.Min(1f, speed) * .8f;
        lift = Ease(lift, g, 3f);
        sluice.localPosition = sluiceAt + sluice.localRotation * Vector3.up * (.13f * lift);
        open = Ease(open, cover.value, 3f);
        lid.localRotation = lidRest * Quaternion.AngleAxis(118f * open, Vector3.right);

        flow = Ease(flow, g / 4f, 2f);
        power = Ease(power, speed * 3f * 29.43f / 100f, 3f);
        missing = Ease(missing, Mathf.Max(0f, load.value * 25f - watts) / 80f, 2f);
        Needle(needles[0], needleRest[0], flow);
        Needle(needles[1], needleRest[1], power);
        Needle(needles[2], needleRest[2], missing);

        warm = Ease(warm, lit, 1.4f);
        glow = Mathf.Abs(warm - lit) < .06f ? lit : warm;
        for (int i = 0; i < 3; i++)
        {
            Show(lamps[i], glow > i + .35f);
            Show(jets[i], g == i + 1);
            Show(gateLeds[i], g > i);
            Show(loadLeds[i], lit > i);
        }
        Show(permitLed, watts >= 25f);
    }
}
