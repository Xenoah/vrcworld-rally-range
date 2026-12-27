using UdonSharp;
using VRC.SDKBase;
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiGate : UdonSharpBehaviour
{
    public KagamiLog log;
    public int number;
    public override void OnPlayerTriggerEnter(VRCPlayerApi player)
    {
        if (player.isLocal) log.Reach(number);
    }
}
