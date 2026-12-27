using System;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.UdonNetworkCalling;
using VRC.Udon.Common;
using VRC.Udon.Common.Interfaces;

// One rally car: a rigid body on four rays, in fixed steps of 1/60 s. The same steps, in the same order,
// as Web/car.js. The driver's computer calculates; everybody else sees the car a quarter of a second late, but smooth.
// Cars pass through each other.
[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiCar : UdonSharpBehaviour
{
    public KagamiRally rally;
    public int number;
    public KagamiSeat driverSeat;
    public KagamiSeat mateSeat;
    public Transform body;
    public Transform[] wheels;            // front left, front right, rear left, rear right
    public Transform hand;                // steering wheel
    public GameObject tail;               // brake lamps
    public AudioSource engineLow;
    public AudioSource engineHigh;
    public AudioSource roll;
    public AudioSource slideSound;
    public AudioSource shots;
    public AudioClip pop;
    public AudioClip crash;
    public AudioClip clunk;
    public ParticleSystem dust;
    public LayerMask ground;
    public KagamiButton[] keys;           // on the dashboard, for the crew only

    // ---- what the driver asks for
    [NonSerialized] public float throttle;
    [NonSerialized] public float brake;
    [NonSerialized] public float steer;
    [NonSerialized] public bool handbrake;

    // ---- what the others need to know
    [UdonSynced] private Vector3 sentPlace;
    [UdonSynced] private Quaternion sentTurn;
    [UdonSynced] private Vector3 sentSpeed;
    [UdonSynced] private double sentAt;
    [UdonSynced] private float sentAngle;
    [UdonSynced] private int sentFlags;             // 1 brake lamps, 2 sliding, 4 throttle, 8 jumped to a new place
    [UdonSynced, NonSerialized] public int phase;   // of the driver's run, see KagamiRally
    [UdonSynced, NonSerialized] public int course;
    [UdonSynced, NonSerialized] public double mark; // server time of the start
    [UdonSynced, NonSerialized] public float penalty;
    [UdonSynced, NonSerialized] public float result;

    // ---- the car
    private const float H = 1f / 60f;
    private const float Mass = 1240f, IX = 1f / 1750f, IY = 1f / 1950f, IZ = 1f / 620f, IM = 1f / 1240f;
    private const float Com = .47f, Track = .775f, Front = 1.30f, Rear = -1.26f, Radius = .33f, Top = .68f, Reach = .80f;
    private const float Spring = 25300f, Damp = 2500f, Stop = 150000f, StopAt = .20f, Roll = 9000f;
    private const float Power = 225000f, Push = 9300f, Brakes = 13500f, Drag = .45f, Rolling = 330f, Down = .35f;
    private float[] gears = { 14f, 21f, 29f, 38f, 47f, 57f };
    private float[] grip = { .76f, .80f, .66f, .80f, .62f, .50f };      // wood, gravel, snow, steel, off the road, off the road in snow
    private Vector3[] probeFrom = { new Vector3(-.258f, .03f, 1f), new Vector3(.258f, .03f, 1f), new Vector3(0f, -.06f, 1.04f), new Vector3(-.258f, .06f, -.98f), new Vector3(.258f, .06f, -.98f), new Vector3(-.279f, .03f, 0f), new Vector3(.279f, .03f, 0f), new Vector3(-.165f, 0f, .075f), new Vector3(.165f, 0f, .075f), new Vector3(-.165f, 0f, -.6f), new Vector3(.165f, 0f, -.6f) };
    private Vector3[] probeTo = { new Vector3(-.86f, .03f, 2f), new Vector3(.86f, .03f, 2f), new Vector3(0f, -.06f, 2.08f), new Vector3(-.86f, .06f, -1.96f), new Vector3(.86f, .06f, -1.96f), new Vector3(-.93f, .03f, 0f), new Vector3(.93f, .03f, 0f), new Vector3(-.55f, .92f, .15f), new Vector3(.55f, .92f, .15f), new Vector3(-.55f, .90f, -1.2f), new Vector3(.55f, .90f, -1.2f) };

    [NonSerialized] public Vector3 p;               // centre of mass
    [NonSerialized] public Quaternion q = Quaternion.identity;
    [NonSerialized] public Vector3 v;
    [NonSerialized] public Vector3 w;
    private Vector3 right = Vector3.right, up = Vector3.up, ahead = Vector3.forward;
    [NonSerialized] public float speed;
    private float side;
    [NonSerialized] public float angle;
    [NonSerialized] public int gear = 1;
    [NonSerialized] public float rpm = 1100f;
    private float cut;
    [NonSerialized] public bool reverse;
    [NonSerialized] public int surface = 1;
    private float[] hub = { .35f, .35f, .35f, .35f };
    private float[] turn = new float[4];
    private float[] load = new float[4];
    private float[] slip = new float[4];
    private float[] press = new float[4];
    private bool[] touch = new bool[4];
    private Vector3[] foot = new Vector3[4];
    private Vector3[] normal = new Vector3[4];
    private Vector3[] mount = { new Vector3(-Track, Top - Com, Front), new Vector3(Track, Top - Com, Front), new Vector3(-Track, Top - Com, Rear), new Vector3(Track, Top - Com, Rear) };
    [NonSerialized] public int contacts;
    [NonSerialized] public float air;
    [NonSerialized] public float hit;
    [NonSerialized] public float slide;

    // ---- where on the road
    private Vector3[] road;
    private float[] half;
    private int near;
    [NonSerialized] public float s;                 // metres from the lake
    [NonSerialized] public float off;               // metres to the right of the middle
    [NonSerialized] public float far;
    [NonSerialized] public float wide = 4f;

    private VRCPlayerApi me;
    private bool mine;
    [NonSerialized] public bool awake;
    private bool driving;                           // the local visitor drives
    private float hold;                             // the brakes stay on after the car was put down
    private float acc;
    private float lost;
    private float still;
    private float empty;
    private float nextSend;
    private bool jumped;
    private Vector3 p0, p1;                         // the last two steps, for a smooth picture
    private Quaternion q0 = Quaternion.identity, q1 = Quaternion.identity;
    private float[] hub0 = new float[4];
    private float[] turn0 = new float[4];
    private Vector3 bay;
    private Quaternion bayTurn;
    private Quaternion handRest;
    private float moveX, moveY, held;
    private bool jump;
    private bool vr;
    private float nextHit;
    private bool audible;
    private bool keysOn = true;
    private float calm;
    private int phaseWas;
    private bool dusty;

    // ---- what arrived, newest first
    private const int Kept = 5;
    private Vector3[] inPlace = new Vector3[Kept];
    private Quaternion[] inTurn = new Quaternion[Kept];
    private Vector3[] inSpeed = new Vector3[Kept];
    private double[] inAt = new double[Kept];
    private bool[] inJump = new bool[Kept];
    private int got;
    private const double Late = .26;

    private void Start()
    {
        me = Networking.LocalPlayer;
        vr = Utilities.IsValid(me) && me.IsUserInVR();
        road = rally.road;
        half = rally.half;
        bay = transform.position;
        bayTurn = transform.rotation;
        handRest = hand.localRotation;
        mine = Networking.IsOwner(gameObject);
        q = bayTurn;
        Axes();
        p = bay + up * Com;
        Snap();
        Find(true);
        Hush();
        Keys(false);
    }

    private void Keys(bool on)
    {
        if (on == keysOn) return;
        keysOn = on;
        for (int i = 0; i < keys.Length; i++) keys[i].DisableInteractive = !on;
    }

    // ================================================================ getting in and out
    // called by the seats
    public void Seated(int place, bool entered)
    {
        if (entered)
        {
            if (place == 0)
            {
                Networking.SetOwner(me, gameObject);
                Take();
                driving = true;
                Wake();
            }
            rally.Board(this, place == 0);
            Keys(true);
            driverSeat.Quiet(true);
            mateSeat.Quiet(true);
        }
        else
        {
            if (place == 0) { driving = false; throttle = 0f; brake = 0f; steer = 0f; handbrake = false; Send(); }
            rally.Leave(this);
            Keys(false);
            driverSeat.Quiet(false);
            mateSeat.Quiet(false);
        }
    }

    public override void OnOwnershipTransferred(VRCPlayerApi player)
    {
        if (Utilities.IsValid(player) && player.isLocal) Take(); else mine = false;
    }

    // the calculation begins where the picture is
    private void Take()
    {
        if (mine) return;
        mine = true;
        if (got > 0)
        {
            q = transform.rotation;
            Axes();
            p = transform.position + up * Com;
            v = speed > 1f || speed < -1f ? inSpeed[0] : Vector3.zero;
            w = Vector3.zero;
        }
        Snap();
        Snap();
        Find(true);
        Wake();
    }

    private void Wake() { awake = true; still = 0f; }

    public bool Empty() { return !driverSeat.Taken() && !mateSeat.Taken(); }

    // ================================================================ the buttons on the dashboard
    private bool Mine(string call)
    {
        if (Networking.IsOwner(gameObject)) return true;
        SendCustomNetworkEvent(NetworkEventTarget.Owner, call);
        return false;
    }

    [NetworkCallable]
    public void Recover()
    {
        if (!Mine(nameof(Recover))) return;
        PutOnRoad(Mathf.Min(s, 23985f), 0f);
        if (driving) rally.Recovered();
    }

    // the co-driver may press the same buttons, but cannot end a run that is on the clock
    private bool Refused() { return NetworkCalling.InNetworkCall && (phase == 1 || phase == 2); }

    [NetworkCallable]
    public void ToStart()
    {
        if (!Mine(nameof(ToStart)) || Refused()) return;
        if (driving) rally.Free();
        float at = rally.Box(course);
        for (int turnNo = 0; turnNo < 8; turnNo++) { if (!rally.Occupied(this, at)) break; at -= 7f; }
        PutOnRoad(at, 0f);
    }

    [NetworkCallable]
    public void ToBay()
    {
        if (!Mine(nameof(ToBay)) || Refused()) return;
        if (driving) rally.Free();
        Put(bay, bayTurn);
    }

    [NetworkCallable]
    public void NextCourse()
    {
        if (!Mine(nameof(NextCourse)) || Refused()) return;
        course = (course + 1) % 5;
        if (driving) rally.Select(course);
        Send();
    }

    public void Voice() { rally.ToggleVoice(); }

    public void Leave() { rally.StepOut(); }

    // ================================================================ putting the car somewhere
    private void Put(Vector3 origin, Quaternion rotation)
    {
        q = rotation;
        Axes();
        p = origin + up * (Com + .03f);
        v = Vector3.zero;
        w = Vector3.zero;
        angle = 0f;
        gear = 1;
        reverse = false;
        air = 0f;
        lost = 0f;
        acc = 0f;
        hold = .4f;
        jumped = true;
        for (int i = 0; i < 4; i++) hub[i] = .35f;
        Snap();
        Snap();
        Find(true);
        Wake();
        Show(1f, 0f);
        Send();
    }

    public void PutOnRoad(float at, float aside)
    {
        int e = Mathf.Clamp((int)(at / 5f), 0, road.Length - 2);
        Vector3 a = road[e], d = road[e + 1] - a;
        Vector3 flat = new Vector3(d.z, 0f, -d.x).normalized;
        near = e;
        Put(a + d * (at / 5f - e) + flat * aside, Quaternion.LookRotation(d, Vector3.up));
    }

    // a free place beside the car, on the road when the car is on the road
    public Vector3 Beside(float sideways)
    {
        Vector3 o = transform.position;
        if (Mathf.Abs(off) > wide + 1f) return o + transform.right * sideways + Vector3.up * .3f;
        int e = Mathf.Clamp((int)(s / 5f), 0, road.Length - 2);
        Vector3 a = road[e], d = road[e + 1] - a, flat = new Vector3(d.z, 0f, -d.x).normalized;
        float turned = Vector3.Dot(flat, transform.right) >= 0f ? sideways : -sideways;
        float x = Mathf.Clamp(off + turned, -wide + .35f, wide - .35f);
        if (Mathf.Abs(x - off) < 1.35f) x = Mathf.Clamp(off - turned, -wide + .35f, wide - .35f);
        return a + d * (s / 5f - e) + flat * x + Vector3.up * .25f;
    }

    // ================================================================ every frame
    private void Update()
    {
        float dt = Mathf.Min(Time.deltaTime, .25f);
        if (!mine) { if (awake) Follow(dt); return; }
        if (!awake) { if (Empty()) Return(dt); return; }
        if (driving) Pedals(dt);
        Find(false);
        float over = Mathf.Abs(off) - wide;
        surface = over > .5f ? (s > 10800f ? 5 : 4) : rally.Surface(s);
        float before = air;
        acc += dt;
        int n = 0;
        while (acc >= H && n < 5)
        {
            Snap();
            Step();
            acc -= H;
            n++;
            if (hold > 0f) hold -= H;
            if (driving && rally.phase == 2) Find(false);
            if (driving) rally.Tick(H, s, off, wide, speed);
        }
        if (n == 5) acc = 0f;
        Sounds(before);
        Show(acc / H, dt);
        Watch(dt);
        if (Time.time >= nextSend) Send();
    }

    private void Snap()
    {
        p0 = p1;
        q0 = q1;
        p1 = p;
        q1 = q;
        for (int i = 0; i < 4; i++) { hub0[i] = hub[i]; turn0[i] = turn[i]; }
    }

    private void Show(float f, float dt)
    {
        Quaternion r = Quaternion.Slerp(q1, q, f);
        transform.SetPositionAndRotation(Vector3.Lerp(p1, p, f) - r * Vector3.up * Com, r);
        for (int i = 0; i < 4; i++) Wheel(i, Mathf.Lerp(hub0[i], hub[i], f), Mathf.Lerp(turn0[i], turn[i], f));
        hand.localRotation = handRest * Quaternion.AngleAxis(angle * -372.4f, Vector3.forward);
        bool lit = brake > .05f && !reverse || handbrake;
        if (tail.activeSelf != lit) tail.SetActive(lit);
    }

    private void Wheel(int i, float h, float t)
    {
        Transform o = wheels[i];
        Vector3 l = o.localPosition;
        l.y = Top - h;
        o.localPosition = l;
        Quaternion r = Quaternion.AngleAxis(t * 57.29578f % 360f, Vector3.right);
        if (i < 2) r = Quaternion.AngleAxis(angle * 57.29578f, Vector3.up) * r;
        o.localRotation = (i & 1) == 0 ? r * Quaternion.AngleAxis(180f, Vector3.up) : r;
    }

    // upside down, far away or falling: back to the road. Standing still without a driver: sleep.
    private void Watch(float dt)
    {
        bool gone = up.y < .25f || far > 27f || p.y < road[near].y - 14f;
        lost = gone && Empty() == false ? lost + dt : 0f;
        if (lost > (far > 60f ? .2f : 1.6f)) { lost = 0f; Recover(); return; }
        if (driving) return;
        still = v.sqrMagnitude < .02f && hold <= 0f ? still + dt : 0f;
        if (still > 1f || (Empty() && gone && far > 60f)) { v = Vector3.zero; w = Vector3.zero; Send(); awake = false; Hush(); }
    }

    // two minutes after the crew has left, the car goes back to the service park
    private void Return(float dt)
    {
        if ((transform.position - bay).sqrMagnitude < 4f) { empty = 0f; return; }
        empty += dt;
        if (empty < 120f) return;
        empty = 0f;
        phase = 0;
        Put(bay, bayTurn);
    }

    // ================================================================ the driver
    public override void InputMoveHorizontal(float value, UdonInputEventArgs args) { moveX = value; }
    public override void InputMoveVertical(float value, UdonInputEventArgs args) { moveY = value; }
    public override void InputJump(bool value, UdonInputEventArgs args) { jump = value; }

    private void Pedals(float dt)
    {
        float x = moveX, y = moveY;
        if (vr)
        {
            float a = Input.GetAxisRaw("Oculus_CrossPlatform_SecondaryIndexTrigger"), b = Input.GetAxisRaw("Oculus_CrossPlatform_PrimaryIndexTrigger");
            throttle = Mathf.Max(a, Mathf.Clamp01(y * 1.4f - .4f));
            brake = Mathf.Max(b, Mathf.Clamp01(-y * 1.4f - .4f));
            steer = Mathf.Sign(x) * Mathf.Pow(Mathf.Abs(x), 1.5f);
            // the trigger that gives gas also presses buttons, so they only work while the car has been standing for a moment
            calm = phase != 1 && phase == phaseWas && speed < 1f && speed > -1f ? calm + dt : 0f;
            phaseWas = phase;
            Keys(calm > 1.2f);
        }
        else
        {
            if (Input.GetKey(KeyCode.UpArrow)) y = 1f; else if (Input.GetKey(KeyCode.DownArrow)) y = -1f;
            if (Input.GetKey(KeyCode.LeftArrow)) x = -1f; else if (Input.GetKey(KeyCode.RightArrow)) x = 1f;
            throttle = Mathf.Clamp01(y);
            brake = Mathf.Clamp01(-y);
            if (Mathf.Abs(x) > .95f || x == 0f)       // keys: the hands need a moment
            {
                float rate = x == 0f ? 5f : x * steer < 0f ? 7f : 3.2f;
                steer = Mathf.MoveTowards(steer, x, rate * dt);
            }
            else steer = Mathf.Sign(x) * x * x;       // a gamepad
        }
        handbrake = jump;
        held = jump && Mathf.Abs(speed) < .8f && throttle < .1f ? held + dt : 0f;
        if (held > 1f) { held = 0f; rally.StepOut(); }
    }

    // ================================================================ physics
    private void Axes()
    {
        right = q * Vector3.right;
        up = q * Vector3.up;
        ahead = q * Vector3.forward;
    }

    // how heavy the car feels at r in direction d
    private float Feel(Vector3 r, Vector3 d)
    {
        Vector3 c = Vector3.Cross(r, d);
        float a = Vector3.Dot(c, right), b = Vector3.Dot(c, up), e = Vector3.Dot(c, ahead);
        return 1f / (IM + a * a * IX + b * b * IY + e * e * IZ);
    }

    private void Kick(Vector3 r, Vector3 j)
    {
        v += j * IM;
        Vector3 c = Vector3.Cross(r, j);
        w += right * (Vector3.Dot(c, right) * IX) + up * (Vector3.Dot(c, up) * IY) + ahead * (Vector3.Dot(c, ahead) * IZ);
    }

    private void Step()
    {
        float vf = Vector3.Dot(v, ahead), vs = Vector3.Dot(v, right), fast = v.magnitude, fwd = Mathf.Abs(vf);
        speed = vf;
        side = vs;
        bool locked = !driving || hold > 0f;

        // pedals: the brake becomes reverse once the car stands
        float gas = throttle, stop = brake;
        if (reverse)
        {
            if ((gas > .05f && vf > -.6f) || (stop < .05f && vf > -.3f)) reverse = false;
            else { float g = gas; gas = stop * -.55f; stop = g; }
        }
        else if (stop > .05f && gas < .05f && vf < .5f) reverse = true;
        if (locked) { gas = 0f; stop = 1f; }
        bool rest = fast < .7f && (Mathf.Abs(gas) < .03f || locked);
        if (rest) stop = 1f;

        // steering: less lock at speed, and the wheels follow the slide a little
        float limit = Mathf.Clamp(Mathf.Atan(31f / Mathf.Max(vf * vf, 1f)) + .13f, .13f, .58f), want = steer * limit;
        if (vf > 5f) want += Mathf.Clamp(Mathf.Atan2(vs, vf), -.6f, .6f) * .72f;
        want = Mathf.Clamp(want, -.6f, .6f);
        angle = Mathf.MoveTowards(angle, want, (Mathf.Abs(want) < Mathf.Abs(angle) ? 5.5f : 3.6f) * H);

        // engine: six gears, only heard, apart from the gap while they change
        float spin = Mathf.Max(slip[0], Mathf.Max(slip[2], slip[3])), rolled = fwd * (1f + spin * .35f);
        float turns = Mathf.Max(1100f + 1500f * Mathf.Abs(gas) * (fast < 3f ? 1.6f : 0f), rolled / gears[gear - 1] * 7600f);
        if (cut > 0f) cut -= H;
        else if (turns > 7350f && gear < 6 && !reverse) { gear++; cut = .13f; }
        else if (gear > 1 && rolled / gears[gear - 2] * 7600f < 6100f) { gear--; cut = .07f; }
        rpm += (Mathf.Min(turns, 7700f) - rpm) * Mathf.Min(1f, 14f * H);
        float drive = gas * Mathf.Min(Push, Power / Mathf.Max(fwd, 5f));
        if (cut > 0f) drive *= .25f;
        if ((vf < -8f && drive < 0f) || vf > 57f) drive = 0f;
        v.y -= 9.81f * H;
        v *= 1f - Drag * fast * H * IM;

        // springs
        contacts = 0;
        RaycastHit g0;
        for (int i = 0; i < 4; i++)
        {
            Vector3 o = p + q * mount[i];
            float x = 0f;
            touch[i] = false;
            load[i] = 0f;
            if (Physics.Raycast(o, -up, out g0, Reach, ground, QueryTriggerInteraction.Ignore))
            {
                Vector3 n = g0.normal;
                if (Vector3.Dot(n, up) > .4f)
                {
                    float d = g0.distance;
                    x = Reach - d;
                    foot[i] = o - up * d - p;
                    normal[i] = n;
                    touch[i] = true;
                    contacts++;
                }
            }
            press[i] = x;
            hub[i] = Mathf.Clamp(Reach - x - Radius, .22f, .47f);
        }
        float down = 0f;
        for (int i = 0; i < 4; i++)
        {
            if (!touch[i]) continue;
            float x = press[i], lift = Vector3.Dot(v + Vector3.Cross(w, foot[i]), normal[i]);
            float f = Spring * x - Damp * lift * (lift > 0f ? 1.15f : .85f) + Roll * (x - press[i ^ 1]);
            if (x > StopAt) f += Stop * (x - StopAt) - Damp * 1.6f * Mathf.Min(lift, 0f);
            f = Mathf.Clamp(f, 0f, 42000f);
            load[i] = f;
            down += f;
        }
        for (int i = 0; i < 4; i++) if (load[i] > 0f) Kick(foot[i], normal[i] * (load[i] * H));

        // tyres
        float mu = grip[surface], most = 0f, soft = surface > 3 ? 4f : 1f;
        Vector3 nose = ahead * Mathf.Cos(angle) + right * Mathf.Sin(angle);
        for (int i = 0; i < 4; i++)
        {
            float push = load[i];
            bool front = i < 2;
            if (push <= 0f) { slip[i] *= .9f; turn[i] += (Mathf.Abs(gas) > .1f ? vf + 6f * gas : vf) / Radius * H; continue; }
            Vector3 c = foot[i], n = normal[i], t = front ? nose : ahead;
            t = (t - n * Vector3.Dot(t, n)).normalized;
            Vector3 a = Vector3.Cross(n, t), u = v + Vector3.Cross(w, c);
            float along = Vector3.Dot(u, t), across = Vector3.Dot(u, a), best = mu * push * H, ml = Feel(c, t), ms = Feel(c, a), jf = drive * (front ? .225f : .275f) * H, js, sl = 0f;
            bool block = !front && handbrake && !rest;
            float brakes = stop * Brakes * (front ? .29f : .21f) * H + Rolling * .25f * H * soft;
            jf -= Mathf.Clamp(along * ml * (rest ? .5f : 1f), -brakes, brakes);
            if (block)
            {
                float m = Mathf.Sqrt(along * along + across * across) + .000001f, k = Mathf.Min(best * .88f, m * Mathf.Min(ml, ms));
                jf = -along / m * k;
                js = -across / m * k;
                sl = Mathf.Min(1f, m * .2f);
            }
            else
            {
                float force = Mathf.Abs(jf);
                if (force > best) { sl = Mathf.Min(1f, force / best - .85f); jf = Mathf.Sign(jf) * best * .93f; }
                float curve = rest ? 1f : Mathf.Sin(1.36f * Mathf.Atan(7.2f * Mathf.Atan(Mathf.Abs(across) / Mathf.Max(Mathf.Abs(along), 1.6f)))), share = jf / best, room = Mathf.Sqrt(Mathf.Max(.05f, 1f - .8f * share * share));
                js = -Mathf.Sign(across) * Mathf.Min(best * curve * room, Mathf.Abs(across) * ms * .85f);
            }
            slip[i] += (sl - slip[i]) * .3f;
            most = Mathf.Max(most, Mathf.Max(sl, Mathf.Clamp01((Mathf.Abs(across) - .9f) * .2f)));
            Kick(c, t * jf + a * js);
            turn[i] += (block ? 0f : along + (gas < 0f ? -7f : 7f) * sl) / Radius * H;
        }
        slide += (most - slide) * .25f;
        if (down > 0f) v -= up * (Down * vf * vf * H * IM);

        // helpers: a calm yaw, level flight
        if (contacts > 0) { air = 0f; w -= up * (Vector3.Dot(w, up) * (handbrake ? .5f : 1.7f) * H); }
        else
        {
            air += H;
            float k = 1.6f * H, d = 1f - .9f * H;
            w = new Vector3(w.x * d - up.z * k, w.y * d, w.z * d + up.x * k);
        }

        // bodywork
        hit *= .85f;
        int probes = up.y > .75f && contacts > 1 ? 7 : 11;
        for (int i = 0; i < probes; i++)
        {
            Vector3 a = p + q * probeFrom[i], d = p + q * probeTo[i] - a;
            float l = d.magnitude;
            d /= l;
            if (!Physics.Raycast(a, d, out g0, l, ground, QueryTriggerInteraction.Ignore)) continue;
            Vector3 n = g0.normal, r = g0.point - p, u = v + Vector3.Cross(w, r);
            float vn = Vector3.Dot(u, n);
            if (vn < 0f)
            {
                float j = -1.18f * vn * Feel(r, n);
                Kick(r, n * j);
                Vector3 t = u - n * vn;
                float m = t.magnitude;
                if (m > .01f) { t /= m; Kick(r, t * -Mathf.Min(.28f * j, m * Feel(r, t))); }
                if (-vn > hit) hit = -vn;
            }
            p += n * (Mathf.Min((g0.distance - l) * Vector3.Dot(d, n), .3f) * .5f);
        }

        w = Vector3.ClampMagnitude(w, 7f);
        if (rest && contacts > 2 && fast < .12f) { v *= .5f; w *= .5f; }
        p += v * H;
        Quaternion dq = new Quaternion(w.x * H * .5f, w.y * H * .5f, w.z * H * .5f, 1f) * q;
        q = dq.normalized;
        Axes();
    }

    // ================================================================ where on the road: a short search, a full one after a jump
    private void Find(bool everywhere)
    {
        Vector3 o = mine ? p - up * Com : transform.position;
        int k = near;
        float best = (road[k] - o).sqrMagnitude;
        if (everywhere) for (int i = 0; i < road.Length; i += 4) { float d = (road[i] - o).sqrMagnitude; if (d < best) { best = d; k = i; } }
        for (int n = 0; n < 60; n++)
        {
            int was = k;
            if (k + 1 < road.Length) { float d = (road[k + 1] - o).sqrMagnitude; if (d < best) { best = d; k++; continue; } }
            if (k > 0) { float d = (road[k - 1] - o).sqrMagnitude; if (d < best) { best = d; k--; } }
            if (k == was) break;
        }
        near = k;
        int e = Mathf.Min(k, road.Length - 2);
        float t = Share(e, o);
        if (t < 0f && e > 0) { float t1 = Share(e - 1, o); if (t1 < 1f) { e--; t = t1; } else t = 0f; }
        t = Mathf.Clamp01(t);
        Vector3 a = road[e], u = road[e + 1] - a, h = o - a;
        s = (e + t) * 5f;
        off = (h.x * u.z - h.z * u.x) / Mathf.Sqrt(u.x * u.x + u.z * u.z);
        far = Mathf.Sqrt(best);
        wide = Mathf.Lerp(half[e], half[e + 1], t);
    }

    private float Share(int e, Vector3 o)
    {
        Vector3 a = road[e], u = road[e + 1] - a;
        return ((o.x - a.x) * u.x + (o.z - a.z) * u.z) / (u.x * u.x + u.z * u.z);
    }

    // ================================================================ the others
    public void Send()
    {
        if (!Networking.IsOwner(gameObject)) return;
        nextSend = Time.time + .125f;
        sentPlace = p - up * Com;
        sentTurn = q;
        sentSpeed = v;
        sentAt = Networking.GetServerTimeInSeconds() - acc;      // the last step was a moment ago
        sentAngle = angle;
        sentFlags = ((brake > .05f && !reverse) || handbrake ? 1 : 0) + (slide > .35f ? 2 : 0) + (throttle > .3f ? 4 : 0) + (jumped ? 8 : 0);
        jumped = false;
        RequestSerialization();
    }

    public override void OnDeserialization()
    {
        if (sentAt < 1.0) return;                     // nobody has moved this car yet
        for (int i = Kept - 1; i > 0; i--) { inPlace[i] = inPlace[i - 1]; inTurn[i] = inTurn[i - 1]; inSpeed[i] = inSpeed[i - 1]; inAt[i] = inAt[i - 1]; inJump[i] = inJump[i - 1]; }
        inPlace[0] = sentPlace;
        inTurn[0] = sentTurn;
        inSpeed[0] = sentSpeed;
        inAt[0] = sentAt;
        inJump[0] = (sentFlags & 8) != 0;
        got = Mathf.Min(got + 1, Kept);
        mine = false;                                 // only somebody else's words arrive here
        awake = true;
        if (got == 1) { transform.SetPositionAndRotation(sentPlace, sentTurn); Find(true); }
    }

    private void Follow(float dt)
    {
        if (got == 0) { awake = false; return; }
        double t = Networking.GetServerTimeInSeconds() - Late;
        int i = 0;
        while (i < got - 1 && inAt[i] > t) i++;
        Vector3 at, was = transform.position;
        Quaternion r;
        float since = (float)(t - inAt[i]);
        if (i == 0 || inJump[i - 1] || inAt[i] > t)   // newer than everything that arrived: go on for a moment
        {
            at = inPlace[i] + inSpeed[i] * Mathf.Clamp(since, 0f, .3f);
            r = inTurn[i];
            v = inSpeed[i];
        }
        else
        {
            float d = (float)(inAt[i - 1] - inAt[i]), x = d > .001f ? since / d : 1f, x2 = x * x, x3 = x2 * x;
            at = inPlace[i] * (2f * x3 - 3f * x2 + 1f) + inPlace[i - 1] * (3f * x2 - 2f * x3) + inSpeed[i] * (d * (x3 - 2f * x2 + x)) + inSpeed[i - 1] * (d * (x3 - x2));
            r = Quaternion.Slerp(inTurn[i], inTurn[i - 1], x);
            v = Vector3.Lerp(inSpeed[i], inSpeed[i - 1], x);
        }
        transform.SetPositionAndRotation(at, r);
        up = r * Vector3.up;
        ahead = r * Vector3.forward;
        bool fresh = (at - was).sqrMagnitude > 900f;
        speed = Vector3.Dot(v, ahead);
        Find(fresh);
        angle = Mathf.MoveTowards(angle, sentAngle, dt * 3f);
        for (int k = 0; k < 4; k++) { turn[k] += speed / Radius * dt; Wheel(k, hub[k], turn[k]); }
        hand.localRotation = handRest * Quaternion.AngleAxis(angle * -372.4f, Vector3.forward);
        bool lit = (sentFlags & 1) != 0;
        if (tail.activeSelf != lit) tail.SetActive(lit);
        slide = Mathf.MoveTowards(slide, (sentFlags & 2) != 0 ? .8f : 0f, dt * 3f);
        throttle = (sentFlags & 4) != 0 ? 1f : 0f;
        contacts = 4;
        surface = rally.Surface(s);
        gear = 1;
        while (gear < 6 && speed > gears[gear - 1] * .95f) gear++;
        rpm = Mathf.Lerp(rpm, Mathf.Max(1100f, Mathf.Abs(speed) / gears[gear - 1] * 7600f), dt * 8f);
        Sounds(0f);
        rally.Ride(this);
        if (since > 4f && sentSpeed.sqrMagnitude < .05f) { awake = false; Hush(); }
    }

    // ================================================================ sound and dust
    private void Hush()
    {
        engineLow.volume = 0f;
        engineHigh.volume = 0f;
        roll.volume = 0f;
        slideSound.volume = 0f;
        if (audible) { engineLow.Stop(); engineHigh.Stop(); roll.Stop(); slideSound.Stop(); audible = false; }
        if (dusty) { dust.Stop(); dusty = false; }
    }

    private void Sounds(float flown)
    {
        bool running = driving || driverSeat.Taken();
        if (!audible) { engineLow.Play(); engineHigh.Play(); roll.Play(); slideSound.Play(); audible = true; }
        float gas = Mathf.Max(throttle, 0f), high = Mathf.Clamp01((rpm - 3100f) / 1800f), loud = running ? .38f + .42f * gas : 0f, k = Mathf.Min(1f, Mathf.Abs(speed) / 34f);
        engineLow.volume = loud * (1f - high);
        engineLow.pitch = rpm / 2600f;
        engineHigh.volume = loud * high * .9f;
        engineHigh.pitch = rpm / 5400f;
        bool snow = surface == 2 || surface == 5, loose = snow || surface == 1 || surface == 4;
        roll.volume = contacts * .25f * k * (snow ? .38f : loose ? .75f : .3f);
        roll.pitch = .7f + k * .5f;
        slideSound.volume = contacts > 0 ? slide * .55f * Mathf.Min(1f, Mathf.Abs(speed) / 7f) : 0f;
        slideSound.pitch = .85f + k * .3f;

        float now = Time.time;
        if (now > nextHit)
        {
            if (flown > .35f && contacts > 1) { shots.PlayOneShot(clunk, Mathf.Min(1f, flown)); nextHit = now + .25f; }
            else if (hit > 2f) { shots.PlayOneShot(crash, Mathf.Min(1f, hit / 9f)); nextHit = now + .3f; }
            else if (cut > .11f && mine) { shots.PlayOneShot(pop, .5f); nextHit = now + .9f; }
        }

        float rate = loose && contacts > 0 ? Mathf.Min(70f, Mathf.Abs(speed) * 1.5f + slide * 55f * Mathf.Min(1f, .3f + Mathf.Abs(speed) / 6f)) : 0f;
        if (rate > 1f != dusty) { dusty = !dusty; if (dusty) dust.Play(); else dust.Stop(); }
        if (!dusty) return;
        var e = dust.emission;
        e.rateOverTimeMultiplier = rate;
        var m = dust.main;
        m.startColor = new ParticleSystem.MinMaxGradient(snow ? new Color(.93f, .96f, .98f, .52f) : new Color(.71f, .63f, .49f, .7f));
    }
}
