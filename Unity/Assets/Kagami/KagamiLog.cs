using System;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.Persistence;

// The visitor's own log. It remembers the highest station, never a position,
// and never moves anybody on entry: every visit begins at the lake.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiLog : UdonSharpBehaviour
{
    public Transform[] stations;
    public GameObject[] plates;           // one name plate per station on the resume terminal
    public GameObject resumeLamp;
    public AudioSource voice;
    public AudioClip chime;
    [NonSerialized] public int current;
    [NonSerialized] public int unlocked;
    [NonSerialized] public bool riding;    // in a car: the car looks after its crew
    private bool ready;
    private float groundedY;
    private bool hasGround;
    private const string Key = "kagami_route1_highest";

    private void Start()
    {
        Board();
        CheckFooting();
    }

    public override void OnPlayerRestored(VRCPlayerApi player)
    {
        if (!player.isLocal || ready) return;
        int saved;
        if (!PlayerData.TryGetInt(player, Key, out saved) || saved < 0 || saved >= stations.Length) saved = 0;
        unlocked = Mathf.Max(unlocked, saved);
        ready = true;
        if (unlocked > saved) PlayerData.SetInt(Key, unlocked);
        Board();
    }

    private void Board()
    {
        for (int i = 0; i < plates.Length; i++) plates[i].SetActive(i == unlocked);
        resumeLamp.SetActive(ready && unlocked > 0);
    }

    // called by the gates; stations count only in order
    public void Reach(int index)
    {
        if (index < 0 || index >= stations.Length || index > unlocked + 1) return;
        current = index;
        if (index <= unlocked) return;
        unlocked = index;
        if (ready) PlayerData.SetInt(Key, unlocked);
        Board();
        if (voice != null)
        {
            voice.transform.position = stations[index].position + Vector3.up * 1.5f;
            voice.PlayOneShot(chime, .6f);
        }
    }

    // called while riding: a car may begin anywhere, so a fall later on leads back to the station that was passed last
    public void Pass(int index)
    {
        if (index < 0 || index >= stations.Length) return;
        current = index;
        Reach(index);
    }

    // called by the button of the resume terminal
    public void Resume()
    {
        if (!ready || unlocked <= 0) return;
        current = unlocked;
        ReturnToStation();
    }

    private void ReturnToStation()
    {
        VRCPlayerApi p = Networking.LocalPlayer;
        Transform t = stations[current];
        if (!Utilities.IsValid(t) || !Utilities.IsValid(p)) return;
        hasGround = false;
        p.SetVelocity(Vector3.zero);
        p.TeleportTo(t.position, t.rotation);
    }

    public override void OnPlayerRespawn(VRCPlayerApi player)
    {
        if (!player.isLocal) return;
        current = 0;
        hasGround = false;
    }

    public void CheckFooting()
    {
        VRCPlayerApi p = Networking.LocalPlayer;
        if (Utilities.IsValid(p))
        {
            float y = p.GetPosition().y;
            if (riding) hasGround = false;
            else if (p.IsPlayerGrounded()) { groundedY = y; hasGround = true; }
            else if (hasGround && y < groundedY - 6f) ReturnToStation();
        }
        SendCustomEventDelayedSeconds(nameof(CheckFooting), .2f);
    }
}
