using UnityEngine;
using UdonSharp;

// CP00, the rest hut: the kettle and the shutter that opens towards the receiver.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiHut : KagamiPart
{
    public KagamiDial kettle;
    public KagamiDial window;
    public GameObject steam;
    public Transform shutter;
    public AudioSource hiss;
    private Quaternion rest;
    private float open;
    private float loud;

    protected override void Begin() { rest = shutter.localRotation; }

    protected override void Step()
    {
        bool hot = kettle.value > 0;
        Show(steam, hot);
        open = Ease(open, window.value, 2.2f);
        shutter.localRotation = rest * Quaternion.AngleAxis(-78f * open, Vector3.forward);
        loud = Ease(loud, hot ? .25f : 0f, 1.7f);
        hiss.volume = loud;
    }
}
