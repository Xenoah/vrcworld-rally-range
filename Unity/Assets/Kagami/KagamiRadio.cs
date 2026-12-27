using UnityEngine;
using UdonSharp;
using VRC.SDKBase;

// CP24. Direct: only pieces of the low tone arrive. Relay: both tones, both needles and the mast lamp.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiRadio : KagamiPart
{
    public KagamiDial relay;
    public Transform[] needles;
    public GameObject directLabel;
    public GameObject relayLabel;
    public GameObject beacon;
    public AudioSource low;
    public AudioSource high;
    public AudioSource noise;
    private Quaternion[] rest;
    private float a;
    private float b;

    protected override void Begin()
    {
        rest = new Quaternion[2];
        rest[0] = needles[0].localRotation;
        rest[1] = needles[1].localRotation;
        low.volume = 0f;
        high.volume = 0f;
        noise.volume = 0f;
    }

    protected override void Step()
    {
        bool on = relay.value > 0;
        double now = Networking.GetServerTimeInSeconds();
        float t = (float)(now - System.Math.Floor(now / 2.0) * 2.0);
        float l = t < .9f ? 1f : 0f;
        float h = t > 1.1f && t < 1.75f ? 1f : 0f;
        float piece = Mathf.PerlinNoise((float)(now - System.Math.Floor(now / 600.0) * 600.0) * 3.1f, .5f) > .52f ? 1f : .15f;
        float lv = on ? l * .9f : l * .45f * piece;
        float hv = on ? h * .9f : h * .06f * piece;
        low.volume = .22f * lv;
        high.volume = .22f * hv;
        noise.volume = on ? .02f : .16f;
        a = Ease(a, on ? .3f + .5f * l : .08f + lv * .8f, 9f);
        b = Ease(b, on ? .3f + .5f * h : .05f + hv, 9f);
        Needle(needles[0], rest[0], a);
        Needle(needles[1], rest[1], b);
        Show(directLabel, !on);
        Show(relayLabel, on);
        float beat = (float)(now - System.Math.Floor(now / 2.4) * 2.4);
        Show(beacon, on && beat < 1.5f);
    }
}
