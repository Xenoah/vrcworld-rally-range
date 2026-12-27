using UnityEngine;
using UdonSharp;
using VRC.SDKBase;

// A seat of a rally car. It moves until the visitor's eyes are where the crew's eyes belong,
// whatever the size of the avatar, and tells the others where that is.
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiSeat : UdonSharpBehaviour
{
    public KagamiCar car;
    public int place;                     // 0 drives, 1 reads the notes
    public VRCStation station;
    public Transform sit;                 // where the station puts the visitor
    public Transform exit;
    public Vector3 eye;                   // in the car
    [UdonSynced] private Vector3 shift;
    private Vector3 rest;
    private VRCPlayerApi who;
    private bool inside;
    private int tries;

    private void Start() { rest = sit.localPosition; }

    public bool Taken() { return Utilities.IsValid(who); }
    public VRCPlayerApi Who() { return who; }
    public void Quiet(bool on) { DisableInteractive = on; }

    public override void Interact()
    {
        if (Taken()) return;
        station.UseStation(Networking.LocalPlayer);
    }

    public void StepOut()
    {
        if (!inside) return;
        exit.SetPositionAndRotation(car.Beside(place == 0 ? 1.75f : -1.75f), Quaternion.Euler(0f, car.transform.eulerAngles.y, 0f));
        station.ExitStation(Networking.LocalPlayer);
    }

    public override void OnStationEntered(VRCPlayerApi player)
    {
        who = player;
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        inside = true;
        Networking.SetOwner(player, gameObject);
        shift = Vector3.zero;
        sit.localPosition = rest;
        car.Seated(place, true);
        tries = 0;
        SendCustomEventDelayedSeconds(nameof(Fit), .4f);
    }

    public override void OnStationExited(VRCPlayerApi player)
    {
        who = null;
        sit.localPosition = rest;
        if (!Utilities.IsValid(player) || !player.isLocal || !inside) return;
        inside = false;
        car.Seated(place, false);
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(who) || who == player) { who = null; sit.localPosition = rest; }
    }

    // the avatar needs a moment to sit down, so look three times
    public void Fit()
    {
        if (!inside) return;
        VRCPlayerApi p = Networking.LocalPlayer;
        Vector3 head = car.transform.InverseTransformPoint(p.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position);
        Vector3 d = eye - head;
        d.x = 0f;
        shift = Vector3.ClampMagnitude(shift + d, .9f);
        sit.localPosition = rest + shift;
        RequestSerialization();
        tries++;
        if (tries < 3) SendCustomEventDelayedSeconds(nameof(Fit), tries == 1 ? .6f : 1.5f);
    }

    public override void OnDeserialization() { sit.localPosition = Taken() ? rest + shift : rest; }
}
