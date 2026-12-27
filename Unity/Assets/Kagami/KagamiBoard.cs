using UnityEngine;
using UnityEngine.UI;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.UdonNetworkCalling;
using VRC.Udon.Common.Interfaces;

// The results of this instance: the eight fastest of every stage. One line for each name.
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiBoard : UdonSharpBehaviour
{
    public Text[] faces;                  // the same table at the service park, half way and on the summit
    public string[] titles;
    [UdonSynced] private string[] names = new string[40];
    [UdonSynced] private int[] times = new int[40];      // hundredths of a second, 0 = nobody
    private const int Rows = 8;

    private void Start()
    {
        for (int i = 0; i < names.Length; i++) if (names[i] == null) names[i] = "";      // an empty place in a synced list must not be null
        Show();
    }

    public void Enter(int course, float time)
    {
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Submit), course, Mathf.RoundToInt(time * 100f));
    }

    [NetworkCallable]
    public void Submit(int course, int time)
    {
        if (!Networking.IsOwner(gameObject) || course < 0 || course > 4 || time < 6000 || time > 360000) return;
        VRCPlayerApi who = NetworkCalling.InNetworkCall ? NetworkCalling.CallingPlayer : Networking.LocalPlayer;
        if (!Utilities.IsValid(who)) return;
        string name = who.displayName;
        int a = course * Rows, place = Rows;
        for (int i = 0; i < Rows; i++) if (times[a + i] == 0 || time < times[a + i]) { place = i; break; }
        int old = Rows - 1;
        for (int i = 0; i < Rows; i++) if (times[a + i] != 0 && names[a + i] == name) { old = i; break; }
        if (place > old || place == Rows) return;
        for (int i = old; i > place; i--) { times[a + i] = times[a + i - 1]; names[a + i] = names[a + i - 1]; }
        times[a + place] = time;
        names[a + place] = name;
        RequestSerialization();
        Show();
    }

    public override void OnDeserialization() { Show(); }

    private void Show()
    {
        for (int c = 0; c < 5; c++)
        {
            string text = titles[c] + "\n";
            for (int i = 0; i < Rows; i++)
            {
                int t = times[c * Rows + i];
                if (t == 0) break;
                string name = names[c * Rows + i];
                if (name.Length > 14) name = name.Substring(0, 13) + "…";
                text += (i + 1) + "  " + Clock(t) + "  " + name + "\n";
            }
            if (times[c * Rows] == 0) text += "まだ記録がありません";
            for (int f = c; f < faces.Length; f += 5) faces[f].text = text;
        }
    }

    private string Clock(int t)
    {
        int sec = t / 100 % 60;
        return t / 6000 + ":" + sec.ToString("00") + "." + (t / 10 % 10);
    }
}
