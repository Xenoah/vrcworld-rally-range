using System;
using UnityEngine;
using UdonSharp;

// CP20. Four shutter leaves; every leaf that closes lets fainter stars appear.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiStars : KagamiPart
{
    public KagamiDial shutter;
    public GameObject[] leaves;
    public GameObject[] groups;
    [NonSerialized] public float dark;   // 0..1, read by KagamiAir for the light in the dome

    protected override void Step()
    {
        int s = shutter.value;
        dark = Ease(dark, s / 4f, 1.6f);
        for (int i = 0; i < leaves.Length; i++) Show(leaves[i], i < s);
        for (int i = 0; i < groups.Length; i++) Show(groups[i], dark > (i + .6f) / 4.4f);
    }
}
