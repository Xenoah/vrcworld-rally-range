using System;
using UnityEngine;
using UdonSharp;

// CP12. A paper sea of clouds on a relief model: the peaks above it are lit and counted.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiCloud : KagamiPart
{
    public KagamiDial level;
    public Transform sheet;
    public GameObject[] peaks;
    public GameObject[] count;
    public float[] heights;
    public float[] levels;
    public float scale;
    [NonSerialized] public int seen;
    private float y;

    protected override void Step()
    {
        float at = levels[level.value];
        y = Ease(y, (at + 3300f) * scale, 3f);
        Vector3 p = sheet.localPosition;
        p.y = y;
        sheet.localPosition = p;
        seen = 0;
        for (int i = 0; i < peaks.Length; i++)
        {
            bool above = heights[i] > at;
            if (above) seen++;
            Show(peaks[i], above);
        }
        for (int i = 0; i < count.Length; i++) Show(count[i], i < seen);
    }
}
