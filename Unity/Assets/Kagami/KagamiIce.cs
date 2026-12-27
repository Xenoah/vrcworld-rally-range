using System;
using UnityEngine;
using UdonSharp;

// CP16. A lamp travels along an ice core; the layers it finds also appear in the cave wall.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiIce : KagamiPart
{
    public KagamiDial lamp;
    public Transform carriage;
    public GameObject[] bands;
    public GameObject[] walls;
    public float first;
    public float step;
    [NonSerialized] public float at;   // read by KagamiAir for the light inside the ice

    protected override void Step()
    {
        at = Ease(at, lamp.value, 5f);
        Vector3 p = carriage.localPosition;
        p.x = first + step * at;
        carriage.localPosition = p;
        for (int i = 0; i < bands.Length; i++)
        {
            bool on = Mathf.Abs(i - at) < .75f;
            Show(bands[i], on);
            Show(walls[i], on);
        }
    }
}
