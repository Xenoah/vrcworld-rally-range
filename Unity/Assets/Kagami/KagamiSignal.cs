using System;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.UdonNetworkCalling;
using VRC.Udon.Common.Interfaces;

// CP32 -> CP00. Synced: when the light left the summit, and when somebody at the lake answered.
// Every client computes the nine ridge lamps from that moment, so a late joiner sees only what is still to come.
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiSignal : UdonSharpBehaviour
{
    public GameObject[] lamps;            // summit first, lake last
    public KagamiMirror aim;
    public Transform lakeNeedle;
    public GameObject lakeSignal;
    public GameObject lakeAuto;
    public GameObject lakeHuman;
    public GameObject lakeTest;
    public Transform summitNeedle;
    public GameObject summitAuto;
    public GameObject summitHuman;
    public AudioSource lakeVoice;
    public AudioSource summitVoice;
    public AudioClip bell;
    public AudioClip brass;
    public AudioClip refuse;

    [UdonSynced] private double sent;
    [UdonSynced] private int serial;
    [UdonSynced] private double replied;
    [UdonSynced] private int answered;    // serial of the signal that was answered

    private const float Between = .8f;
    private const float Lit = 2.4f;
    private const float Again = 15f;
    private const float Arrives = 6.4f;
    private const float Fades = 90f;

    private bool awake;
    private int shown;
    private int shownAnswer;
    private int rang;
    private int waiting = -1;
    private double arrived;
    private bool tested;
    private Quaternion lakeRest;
    private Quaternion summitRest;
    private float nextLook;

    private void Start()
    {
        lakeRest = lakeNeedle.localRotation;
        summitRest = summitNeedle.localRotation;
        arrived = Networking.GetServerTimeInSeconds();
        awake = true;
    }

    private float Since(double moment)
    {
        double d = Networking.GetServerTimeInSeconds() - moment;
        return d > 100000.0 ? 100000f : d < -100000.0 ? -100000f : (float)d;
    }

    // ---- summit
    public void Send()
    {
        if (!aim.Aligned() || Locked()) { summitVoice.PlayOneShot(refuse); return; }
        waiting = serial;
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Transmit));
        SendCustomEventDelayedSeconds(nameof(Insist), 2f);
    }

    // a car has reached the summit on the clock: the mountain answers by itself
    public void Celebrate()
    {
        if (Locked()) return;
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Transmit));
    }

    private bool Locked()
    {
        float d = Since(sent);
        return serial > 0 && d > -2f && d < Again;
    }

    // The owner decides, so two people who press together still start one signal.
    [NetworkCallable]
    public void Transmit()
    {
        if (!Networking.IsOwner(gameObject) || Locked()) return;
        serial++;
        sent = Networking.GetServerTimeInSeconds();
        RequestSerialization();
        Wake();
    }

    // If the owner left in that very moment nobody decided. Then the sender takes over.
    public void Insist()
    {
        if (waiting != serial || Locked()) return;
        waiting = -1;
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        Transmit();
    }

    // ---- lake
    public bool CanReply()
    {
        float d = Since(sent);
        return serial > 0 && answered != serial && d >= Arrives && d < Fades;
    }

    public void Reply()
    {
        if (!CanReply()) { lakeVoice.PlayOneShot(refuse); return; }
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Answer));
    }

    [NetworkCallable]
    public void Answer()
    {
        if (!Networking.IsOwner(gameObject) || !CanReply()) return;
        answered = serial;
        replied = Networking.GetServerTimeInSeconds();
        RequestSerialization();
        Wake();
    }

    // ---- everybody
    public override void OnDeserialization() { Wake(); }

    private void Wake()
    {
        awake = true;
        nextLook = 0f;
        if (shown != serial)
        {
            shown = serial;
            if (Since(sent) < 2f) summitVoice.PlayOneShot(brass);
        }
        if (shownAnswer != answered)
        {
            shownAnswer = answered;
            if (Since(replied) < 2f) { lakeVoice.PlayOneShot(bell); summitVoice.PlayOneShot(bell); }
        }
    }

    private void Update()
    {
        if (!awake) return;
        float after = serial > 0 && answered == serial ? Since(replied) : 100000f;
        float swing = Swing(after) * .85f;
        lakeNeedle.localRotation = lakeRest * Quaternion.AngleAxis(-240f * swing, Vector3.forward);
        summitNeedle.localRotation = summitRest * Quaternion.AngleAxis(-240f * swing, Vector3.forward);
        if (Time.time < nextLook) return;
        nextLook = Time.time + .05f;

        float d = serial > 0 ? Since(sent) : 100000f;
        float test = Since(arrived) - 4f;                     // a short greeting for the one who has just arrived
        bool quiet = d > 30f;
        for (int i = 0; i < lamps.Length; i++)
        {
            float t = d - i * Between;
            Show(lamps[i], (t >= 0f && t < Lit) || (i == 0 && quiet && test >= 0f && test < Lit));
        }
        bool human = after < 60f;
        bool here = d >= Arrives && d < Fades;
        bool byItself = d >= (lamps.Length - 1) * Between + Lit && d < Fades && answered != serial;
        Show(lakeSignal, here);
        Show(lakeAuto, byItself);
        Show(summitAuto, byItself);
        Show(lakeHuman, human);
        Show(summitHuman, human);
        Show(lakeTest, quiet && test >= 0f && test < 8f);
        if (here && rang != serial)
        {
            rang = serial;
            if (d < 9f) lakeVoice.PlayOneShot(bell);
        }
        if (quiet && !tested && test >= 0f)
        {
            tested = true;
            if (test < 1f) lakeVoice.PlayOneShot(bell, .35f);
        }
        if (d > Fades + 1f && after > 61f && test > 9f) awake = false;
    }

    private float Swing(float t)
    {
        if (t < 0f || t > 3.2f) return 0f;
        float up = Mathf.Sin(Mathf.Min(t / .5f, 1f) * Mathf.PI * .5f);
        return Mathf.Max(0f, t < .9f ? up : up * Mathf.Exp(-(t - .9f) * 1.7f) * Mathf.Cos((t - .9f) * 2.2f));
    }

    private void Show(GameObject o, bool on)
    {
        if (o.activeSelf != on) o.SetActive(on);
    }
}
