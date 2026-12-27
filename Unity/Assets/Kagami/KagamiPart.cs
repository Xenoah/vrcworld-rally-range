using System;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;

// What all exhibits share. It sleeps until the visitor is near, and when the visitor arrives
// every moving part starts where the dials say it should be, without an animation from zero.
public abstract class KagamiPart : UdonSharpBehaviour
{
    public Transform centre;
    public float reach = 45f;
    [NonSerialized] public bool near;
    protected float dt;
    protected bool snap = true;

    private void Start()
    {
        Begin();
        Look();
    }

    protected virtual void Begin() { }
    protected virtual void Step() { }

    public void Look()
    {
        VRCPlayerApi p = Networking.LocalPlayer;
        bool was = near;
        near = Utilities.IsValid(p) && (p.GetPosition() - centre.position).sqrMagnitude < reach * reach;
        if (near && !was) snap = true;
        SendCustomEventDelayedSeconds(nameof(Look), .5f);
    }

    private void Update()
    {
        if (!near) return;
        dt = Mathf.Min(Time.deltaTime, .05f);
        Step();
        snap = false;
    }

    protected float Ease(float from, float to, float rate)
    {
        return snap ? to : from + (to - from) * (1f - Mathf.Exp(-dt * rate));
    }

    protected void Show(GameObject o, bool on)
    {
        if (o.activeSelf != on) o.SetActive(on);
    }

    // Dials run over 240 degrees, clockwise.
    protected void Needle(Transform t, Quaternion rest, float share)
    {
        t.localRotation = rest * Quaternion.AngleAxis(-240f * Mathf.Clamp(share, -.02f, 1.04f), Vector3.forward);
    }
}
