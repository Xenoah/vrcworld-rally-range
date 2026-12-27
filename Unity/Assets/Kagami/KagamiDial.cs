using UnityEngine;
using UdonSharp;
using VRC.SDKBase;

// One whole number that everybody shares: a gate, a lamp count, a direction.
// Whoever presses a button takes the dial over. Late joiners receive the number, never the presses.
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiDial : UdonSharpBehaviour
{
    public int low;
    public int high = 1;
    public bool wrap;
    public bool toggle;
    public AudioSource voice;
    public AudioClip turned;
    [UdonSynced] public int value;
    private int heard;

    private void Start() { heard = value; }

    public void Turn(int delta)
    {
        int n = value + delta;
        if (toggle) n = value > low ? low : high;
        else if (wrap) n = n > high ? low : n < low ? high : n;
        Put(n);
    }

    public void Put(int n)
    {
        n = Mathf.Clamp(n, low, high);
        if (n == value) return;
        if (!Networking.IsOwner(gameObject)) Networking.SetOwner(Networking.LocalPlayer, gameObject);
        value = n;
        RequestSerialization();
        Sound();
    }

    public override void OnDeserialization() { Sound(); }

    private void Sound()
    {
        if (heard == value) return;
        heard = value;
        if (voice != null && turned != null) voice.PlayOneShot(turned);
    }
}
