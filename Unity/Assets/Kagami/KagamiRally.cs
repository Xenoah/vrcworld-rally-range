using System;
using UnityEngine;
using UnityEngine.UI;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.Persistence;

// The competition as the local visitor lives it: start signal, clock, penalties, pace notes, personal bests.
// The same rules as Web/rally.js. What the others need to know of a run is synced by the car.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiRally : UdonSharpBehaviour
{
    [Header("Road, one point every 5 m")]
    public Vector3[] road;
    public float[] half;
    public int[] surfaceFrom;             // metres
    public int[] surfaceKind;             // 0 wood, 1 gravel, 2 snow, 3 steel

    [Header("Stages: four, and the whole climb as the fifth")]
    public float[] starts;
    public float[] finishes;
    public string[] titles;
    public float back;                    // the car stands this far behind the line
    public GameObject[] lights;           // six for each start: five red ones and the green one

    [Header("Pace notes: from, to, direction, kind, flags, distance to the next")]
    public float[] notes;
    public GameObject cockpit;
    public GameObject[] iconsNow;
    public GameObject[] iconsNext;
    public Text screen;
    public Text distance;
    public AudioSource mate;              // the co-driver
    public AudioClip[] wordNote;          // in the order of the icons
    public AudioClip[] wordFlag;          // long, tightens, opens
    public AudioClip[] wordDistance;
    public int[] metres;                  // that go with wordDistance
    public AudioClip[] wordCount;         // go, 1, 2, 3, 4, 5
    public AudioClip wordReady;
    public AudioClip wordFalse;
    public AudioClip wordReset;
    public AudioClip wordDone;
    public AudioClip wordBest;
    public AudioClip beep;
    public AudioClip beepGo;

    [Header("Others")]
    public KagamiCar[] cars;
    public KagamiBoard board;
    public KagamiLog log;
    public KagamiSignal signal;

    // 0 free, 1 at the line, 2 on the clock, 3 finished
    [NonSerialized] public int phase;
    [NonSerialized] public int course;
    [NonSerialized] public float time;
    [NonSerialized] public float penalty;
    [NonSerialized] public float last;
    [NonSerialized] public bool record;
    private const float Nose = 2.05f;
    private double run;                   // the clock itself: 80,000 small steps would drift by a second in single precision
    private float left;
    private float nose0;
    private int gate;
    private int splits;
    private int[] split = new int[33];    // hundredths of a second
    private float[] best = new float[5];
    private string[] bestSplit = { "", "", "", "", "" };
    private int[] bestNow = new int[0];
    private bool restored;
    private bool voice = true;

    private KagamiCar car;
    private bool driving;
    private float at;
    private float v;
    private int note;
    private int called = -1;
    private int shownNow = -1;
    private int shownNext = -1;
    private string line = "";
    private float lineUntil;
    private float nextLook;
    private AudioClip[] queue = new AudioClip[12];
    private int queued;
    private int spoken;
    private float speakAt;

    private void Start()
    {
        cockpit.SetActive(false);
        Look();
    }

    public int Surface(float s)
    {
        int k = 1;
        for (int i = 0; i < surfaceFrom.Length; i++) { if (s < surfaceFrom[i]) break; k = surfaceKind[i]; }
        return k;
    }

    // ================================================================ the crew
    public void Board(KagamiCar c, bool drives)
    {
        car = c;
        driving = drives;
        log.riding = true;
        course = c.course;
        cockpit.transform.SetParent(c.body, false);
        cockpit.transform.localPosition = Vector3.zero;
        cockpit.transform.localRotation = Quaternion.identity;
        cockpit.SetActive(true);
        if (drives) Free();
        Say(titles[course], 4f);
        Aim(c.s);
    }

    public void Leave(KagamiCar c)
    {
        if (car != c) return;
        if (driving) Free();
        car = null;
        driving = false;
        log.riding = false;
        log.current = Mathf.RoundToInt(c.s / 750f);
        cockpit.SetActive(false);
        Quiet();
    }

    public void StepOut()
    {
        if (car == null) return;
        if (Mathf.Abs(car.speed) > 1.5f) { Say("止まってから", 2f); return; }
        if (driving) car.driverSeat.StepOut(); else car.mateSeat.StepOut();
    }

    public void ToggleVoice()
    {
        voice = !voice;
        if (!voice) Quiet();
        Say(voice ? "読み上げ あり" : "読み上げ なし", 2f);
    }

    // ================================================================ the rules, called by the driver's car in every step
    public float Box(int c) { return starts[c] - back; }

    public bool Occupied(KagamiCar but, float s)
    {
        for (int i = 0; i < cars.Length; i++) if (cars[i] != but && Mathf.Abs(cars[i].s - s) < 5.5f && cars[i].far < 12f) return true;
        return false;
    }

    public void Select(int c)
    {
        course = c;
        Free();
        Say(titles[c], 4f);
    }

    public void Free()
    {
        phase = 0;
        time = 0f;
        penalty = 0f;
        Tell();
        if (car != null) Aim(car.s);
    }

    public void Recovered()
    {
        if (phase == 2)
        {
            penalty += 10f;
            Quiet();
            Speak(wordReset);
            Say("復帰 +10 秒", 4f);
            Tell();
        }
        Aim(car.s);
    }

    private void Tell()
    {
        if (car == null || !driving) return;
        car.phase = phase;
        car.course = course;
        car.penalty = penalty;
        car.result = last;
        double now = Networking.GetServerTimeInSeconds();
        car.mark = phase == 1 ? now + left : now - time;
        car.Send();
    }

    public void Tick(float dt, float s, float off, float wide, float speed)
    {
        float nose = s + Nose;
        at = s;
        v = speed;
        if (phase == 0 || phase == 3)
        {
            if (speed < .35f && speed > -.35f && Mathf.Abs(off) < wide + .5f)
                for (int i = 0; i < 4; i++)
                {
                    float a = starts[i];
                    if (nose < a - 4.6f || nose > a + .1f) continue;
                    if (i != (course == 4 ? 0 : course)) course = i;
                    phase = 1;
                    left = 6f;
                    penalty = 0f;
                    time = 0f;
                    Quiet();
                    Speak(wordReady);
                    Say(titles[course] + "\n合図を待つ", 5f);
                    Aim(s);
                    Tell();
                }
        }
        else if (phase == 1)
        {
            int was = Mathf.CeilToInt(left);
            left -= dt;
            int n = Mathf.CeilToInt(left);
            if (n != was && n > 0 && n < 6) mate.PlayOneShot(beep, .5f);
            float a = starts[course];
            if (nose < a - 6f || Mathf.Abs(off) > wide + 3f) Free();
            else if (left <= 0f)
            {
                mate.PlayOneShot(beepGo, .6f);
                if (voice) mate.PlayOneShot(wordCount[0]);
                Begin(-left);
            }
            else if (nose > a + .35f)
            {
                mate.PlayOneShot(beepGo, .6f);
                Begin(0f);
                penalty = 5f;
                Speak(wordFalse);
                Say("フライング +5 秒", 4f);
                Tell();
            }
        }
        else
        {
            float t0 = time, end = finishes[course];
            run += dt;
            time = (float)run;
            while (gate * 750f < nose && gate * 750f < end)
            {
                int c = Hundredths(t0 + dt * Share(gate * 750f, nose) + penalty);
                split[splits] = c;
                if (splits < bestNow.Length) { int d = c - bestNow[splits]; Say("CP" + gate.ToString("00") + "\n" + (d < 0 ? "−" : "+") + Tenths(Mathf.Abs(d)), 4f); }
                else Say("CP" + gate.ToString("00") + "\n" + Clock(c * .01f), 4f);
                splits++;
                gate++;
            }
            if (nose >= end) Finish(t0 + dt * Share(end, nose) + penalty);
        }
        nose0 = nose;
    }

    private float Share(float x, float nose) { return Mathf.Clamp01((x - nose0) / Mathf.Max(.000001f, nose - nose0)); }

    private void Begin(float t)
    {
        phase = 2;
        run = t;
        time = t;
        penalty = 0f;
        splits = 0;
        gate = Mathf.CeilToInt((starts[course] + 1f) / 750f);
        string[] b = bestSplit[course].Split(',');
        int n = bestSplit[course].Length > 0 ? b.Length : 0;
        bestNow = new int[n];
        for (int i = 0; i < n; i++) { int x; bestNow[i] = int.TryParse(b[i], out x) ? x : 0; }
        Tell();
    }

    private void Finish(float t)
    {
        last = Hundredths(t) * .01f;
        phase = 3;
        float b = best[course];
        record = b <= 0f || last < b;
        Quiet();
        Speak(record && b > 0f ? wordBest : wordDone);
        Say(titles[course] + "\n" + Clock(last), 14f);
        if (record)
        {
            best[course] = last;
            string all = "";
            for (int i = 0; i < splits; i++) all += (i > 0 ? "," : "") + split[i];
            bestSplit[course] = all;
            Keep(course);
        }
        board.Enter(course, last);
        Tell();
        Arrived();
        if (course > 2) signal.Celebrate();
    }

    // the station behind the finish counts too: the next stage begins beyond it
    private void Arrived() { log.Pass(Mathf.RoundToInt(finishes[course] / 750f)); }

    // ================================================================ personal bests
    private string Key(int c) { return "kagami_rally1_" + c; }

    public override void OnPlayerRestored(VRCPlayerApi player)
    {
        if (!player.isLocal || restored) return;
        restored = true;
        for (int c = 0; c < 5; c++)
        {
            float t;
            string x;
            if (!PlayerData.TryGetFloat(player, Key(c), out t) || t <= 0f) t = 0f;
            if (best[c] > 0f && (t <= 0f || best[c] < t)) { Keep(c); continue; }   // driven before the memory had arrived
            best[c] = t;
            if (PlayerData.TryGetString(player, Key(c) + "s", out x) && x != null) bestSplit[c] = x;
        }
    }

    private void Keep(int c)
    {
        if (!restored) return;
        PlayerData.SetFloat(Key(c), best[c]);
        PlayerData.SetString(Key(c) + "s", bestSplit[c]);
    }

    public float Best(int c) { return best[c]; }

    // ================================================================ every frame: notes, clock, words
    // the co-driver's car is moved by somebody else, so it reports here
    public void Ride(KagamiCar c)
    {
        if (c != car || driving) return;
        at = c.s;
        v = c.speed;
        course = c.course;
        if (c.phase == 3 && phase == 2) Arrived();
        phase = c.phase;
        penalty = c.penalty;
        last = c.result;
        time = phase == 2 ? (float)(Networking.GetServerTimeInSeconds() - c.mark) : 0f;
    }

    private void Update()
    {
        if (car == null) return;
        Notes();
        Talk();
        if (Time.time < nextLook) return;
        nextLook = Time.time + .1f;
        Dash();
        int cp = Mathf.RoundToInt((at + 1f) / 750f);
        if (Mathf.Abs(at - cp * 750f) < Mathf.Max(6f, Mathf.Abs(v) * .3f)) log.Pass(cp);
    }

    private int Count() { return notes.Length / 6; }

    private void Aim(float s)
    {
        int k = 0, n = Count();
        while (k < n && notes[k * 6 + 1] < s) k++;
        note = k;
        called = k - 1;
        at = s;
    }

    private void Notes()
    {
        int n = Count();
        if (note < n && notes[note * 6] < at - 400f) Aim(at);
        if (note < n)
        {
            float from = notes[note * 6], to = notes[note * 6 + 1];
            if (called < note && from - at < 26f + 2.1f * Mathf.Max(v, 0f)) { called = note; Read(note); }
            if (at > to - 2f || (at > from + 12f && note + 1 < n && notes[note * 6 + 6] - at < 26f + v)) note++;
        }
        shownNow = Icon(iconsNow, shownNow, note < n ? Picture(note) : -1);
        shownNext = Icon(iconsNext, shownNext, note + 1 < n ? Picture(note + 1) : -1);
    }

    // left hairpin, 1..6, square; the same to the right; crest, jump, bridge, tunnel, finish
    private int Picture(int k)
    {
        int dir = (int)notes[k * 6 + 2], kind = (int)notes[k * 6 + 3], flags = (int)notes[k * 6 + 4];
        if (kind > 6) return 16 + kind - 7;
        return (dir < 0 ? 0 : 8) + ((flags & 8) != 0 ? 7 : kind);
    }

    private int Icon(GameObject[] all, int was, int now)
    {
        if (was == now) return was;
        if (was >= 0) all[was].SetActive(false);
        if (now >= 0) all[now].SetActive(true);
        return now;
    }

    private void Read(int k)
    {
        int flags = (int)notes[k * 6 + 4];
        float gap = notes[k * 6 + 5];
        Speak(wordNote[Picture(k)]);
        if ((flags & 1) != 0) Speak(wordFlag[0]);
        if ((flags & 2) != 0) Speak(wordFlag[1]);
        if ((flags & 4) != 0) Speak(wordFlag[2]);
        int d = -1;
        for (int i = 0; i < metres.Length; i++) if (metres[i] <= gap * 1.12f) d = i;
        if (d >= 0 && gap >= 28f) Speak(wordDistance[d]);
    }

    private void Speak(AudioClip c)
    {
        if (!voice || queued - spoken >= queue.Length) return;
        queue[queued % queue.Length] = c;
        queued++;
    }

    private void Quiet() { spoken = queued; }

    private void Talk()
    {
        if (spoken >= queued || Time.time < speakAt) return;
        AudioClip c = queue[spoken % queue.Length];
        spoken++;
        mate.PlayOneShot(c, 1f);
        speakAt = Time.time + Mathf.Max(.06f, c.length - .06f);
    }

    private void Say(string text, float seconds)
    {
        line = text;
        lineUntil = Time.time + seconds;
        nextLook = 0f;
    }

    private void Dash()
    {
        string head = Time.time < lineUntil ? line : phase == 2 ? titles[course] + "\n" + Clock(time + penalty) : phase == 3 ? "ゴール\n" + Clock(last) : phase == 1 ? titles[course] + "\n合図を待つ" : titles[course] + "\n" + (best[course] > 0f ? "自己 " + Clock(best[course]) : "記録なし");
        screen.text = head + "\n" + Mathf.RoundToInt(Mathf.Abs(v) * 3.6f) + " km/h  " + (car.reverse ? "R" : Mathf.Abs(v) < .3f ? "N" : car.gear.ToString());
        float d = note < Count() ? notes[note * 6] - at : -1f;
        distance.text = d > 3f ? (Mathf.RoundToInt(d / 5f) * 5).ToString() : "";
    }

    private int Hundredths(float t) { return Mathf.RoundToInt(t * 100f); }
    private string Tenths(int hundredths) { return (hundredths / 100) + "." + (hundredths / 10 % 10); }

    public string Clock(float t)
    {
        int h = Mathf.FloorToInt(t * 10f + .01f), m = h / 600, sec = h / 10 % 60;
        return m + ":" + sec.ToString("00") + "." + h % 10;
    }

    // ================================================================ start signals, for everybody
    public void Look()
    {
        SendCustomEventDelayedSeconds(nameof(Look), .1f);
        double now = Networking.GetServerTimeInSeconds();
        for (int i = 0; i < 4; i++)
        {
            int lit = -1;
            for (int k = 0; k < cars.Length; k++)
            {
                KagamiCar c = cars[k];
                if ((c.course == 4 ? 0 : c.course) != i || (c.phase != 1 && c.phase != 2)) continue;
                float d = (float)(c.mark - now);
                if (c.phase == 1 && d > -1f && d < 5f) lit = Mathf.Clamp(4 - (int)d, 0, 4);
                else if (c.phase == 2 && d > -3f) lit = 5;
            }
            for (int k = 0; k < 6; k++)
            {
                GameObject o = lights[i * 6 + k];
                bool on = lit == 5 ? k == 5 : k <= lit;
                if (o.activeSelf != on) o.SetActive(on);
            }
        }
    }
}
