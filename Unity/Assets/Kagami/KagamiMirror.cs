using System;
using UnityEngine;
using UdonSharp;

// The signal mirror, at the lake and at the summit. Two dials move the far mark into the ring.
// "Assist" sets both dials, so that nobody needs fine finger movements.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiMirror : KagamiPart
{
    public KagamiDial across;
    public KagamiDial height;
    public Transform mark;
    public Transform yoke;
    public Transform mirror;
    public Transform needle;
    public GameObject aligned;
    public GameObject distance;
    public AudioSource voice;
    public AudioClip chime;
    [NonSerialized] public bool ok;
    private Vector3 markAt;
    private Quaternion markTurn;
    private Quaternion yokeRest;
    private Quaternion mirrorRest;
    private Quaternion needleRest;
    private float x;
    private float y;

    protected override void Begin()
    {
        markAt = mark.localPosition;
        markTurn = mark.localRotation;
        yokeRest = yoke.localRotation;
        mirrorRest = mirror.localRotation;
        needleRest = needle.localRotation;
    }

    public bool Aligned() { return across.value == 4 && height.value == 4; }

    public void Assist()
    {
        across.Put(4);
        height.Put(4);
    }

    protected override void Step()
    {
        x = Ease(x, across.value - 4, 7f);
        y = Ease(y, height.value - 4, 7f);
        mark.localPosition = markAt + markTurn * new Vector3(x * .055f, y * .055f, 0f);
        yoke.localRotation = yokeRest * Quaternion.AngleAxis(4f * x, Vector3.up);
        mirror.localRotation = mirrorRest * Quaternion.AngleAxis(-3.2f * y, Vector3.right);
        Needle(needle, needleRest, Mathf.Max(0f, 1f - Mathf.Sqrt(x * x + y * y) / 5.2f) * .92f);
        bool now = Aligned();
        if (now && !ok && !snap) voice.PlayOneShot(chime);
        ok = now;
        Show(aligned, now);
        if (distance != null) Show(distance, now);
    }
}
