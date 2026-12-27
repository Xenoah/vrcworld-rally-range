using System;
using UnityEngine;
using UdonSharp;

// CP28. Two pictures of the far target slide over each other; the angle gives the distance.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiRange : KagamiPart
{
    public KagamiDial angle;
    public Transform image;
    public GameObject overlap;
    public GameObject distance;
    public int solution;
    public float step;
    public AudioSource voice;
    public AudioClip chime;
    [NonSerialized] public bool ok;
    private Vector3 at;
    private Quaternion turn;
    private float x;

    protected override void Begin()
    {
        at = image.localPosition;
        turn = image.localRotation;
    }

    protected override void Step()
    {
        x = Ease(x, angle.value - solution, 7f);
        image.localPosition = at + turn * new Vector3(x * step, 0f, 0f);
        bool hit = angle.value == solution;
        if (hit && !ok && !snap) voice.PlayOneShot(chime);
        ok = hit;
        Show(overlap, hit);
        Show(distance, hit);
    }
}
