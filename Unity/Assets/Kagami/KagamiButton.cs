using UnityEngine;
using UdonSharp;
using VRC.SDKBase;

// A brass button. It turns a dial by one step, or calls one event of an exhibit.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiButton : UdonSharpBehaviour
{
    public KagamiDial dial;
    public int delta = 1;
    public UdonSharpBehaviour target;
    public string call;
    public AudioSource voice;
    public AudioClip click;
    private Vector3 rest;

    private void Start() { rest = transform.localPosition; }

    public override void Interact()
    {
        if (voice != null)
        {
            voice.transform.position = transform.position;
            voice.PlayOneShot(click);
        }
        transform.localPosition = rest - transform.localRotation * Vector3.up * .010f;
        SendCustomEventDelayedSeconds(nameof(Release), .13f);
        if (dial != null) dial.Turn(delta);
        if (target != null) target.SendCustomEvent(call);
    }

    public void Release() { transform.localPosition = rest; }
}
