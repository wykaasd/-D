using UnityEngine;

[RequireComponent(typeof(VehicleInteraction))]
public sealed class StreetServices : MonoBehaviour
{
    public enum Counter { None, Fuel, Market }
    public Counter OpenCounter { get; private set; }
    public int Yen { get; private set; } = 12400;
    public float Litres { get; private set; } = 18;
    public int Focus { get; private set; } = 40;
    public bool HasFuel => Litres > 0;
    const float Capacity = 50f;
    const int YenPerLitre = 135;
    readonly string[] goods = { "罐装咖啡", "功能饮料", "梅子饭团" };
    readonly int[] prices = { 120, 210, 150 };
    readonly int[] boost = { 12, 25, 16 };
    readonly Vector3[] pumps = { new Vector3(-2.155f,0,-4.726f), new Vector3(-3.905f,0,-5.774f) };
    readonly Vector3 door = new Vector3(-1.55f,.14f,5.38f);
    VehicleInteraction interaction;
    Rigidbody chassis;
    float messageUntil;
    string message;
    Font font;
    bool showHud = true;

    void Awake()
    {
        interaction = GetComponent<VehicleInteraction>();
        chassis = GetComponent<Rigidbody>();
        font = Font.CreateDynamicFontFromOSFont(new[] { "Microsoft YaHei", "SimHei", "Arial" }, 20);
    }

    void OnDestroy()
    {
        if (font) Destroy(font);
    }

    void FixedUpdate()
    {
        if (!interaction.IsDriving) return;
        float metres = Vector3.ProjectOnPlane(chassis.velocity,Vector3.up).magnitude * Time.fixedDeltaTime;
        Litres = Mathf.Max(0,Litres - metres * .000095f);
    }

    public Counter Nearby()
    {
        if (!interaction.IsOnFoot) return Counter.None;
        var pos = interaction.Walker.position;
        if (Vector3.Distance(pos,door) < 1.85f) return Counter.Market;
        foreach (var pump in pumps)
            if (Vector3.Distance(pos,pump) < 2.35f) return Counter.Fuel;
        return Counter.None;
    }

    public void Notice(string text)
    {
        message = text;
        messageUntil = Time.unscaledTime + 2.5f;
    }

    public bool Open()
    {
        var target = Nearby();
        if (target == Counter.None) return false;
        if (target == Counter.Fuel && Mathf.Min(Vector3.Distance(transform.position,pumps[0]),
            Vector3.Distance(transform.position,pumps[1])) > 5.5f)
        {
            Notice("请把车停在油机旁");
            return false;
        }
        OpenCounter = target;
        interaction.Walker.GetComponent<ThirdPersonWalker>().enabled = false;
        messageUntil = 0;
        return true;
    }

    public void Close()
    {
        if (interaction.IsOnFoot) interaction.Walker.GetComponent<ThirdPersonWalker>().enabled = true;
        OpenCounter = Counter.None;
        messageUntil = 0;
    }

    float Dispense(int index)
    {
        return Mathf.Min(Capacity - Litres,index == 0 ? 5 : index == 1 ? 10 : Capacity);
    }

    int Cost(int index)
    {
        return OpenCounter == Counter.Market ? prices[index] : Mathf.CeilToInt(Dispense(index) * YenPerLitre);
    }

    public bool Purchase(int index)
    {
        if (index < 0 || index >= goods.Length || OpenCounter == Counter.None || OpenCounter != Nearby()) return false;
        int cost = Cost(index);
        if (cost > Yen) { Notice("余额不足"); return false; }
        if (OpenCounter == Counter.Fuel)
        {
            if (cost == 0) { Notice("油箱已满"); return false; }
            float added = Dispense(index);
            Litres += added;
            Notice($"加油 {added:0.00} L    − ¥{cost}");
        }
        else
        {
            if (Focus >= 100) { Notice("专注度已满"); return false; }
            int gain = Mathf.Min(100 - Focus, boost[index]);
            Focus += gain;
            Notice($"{goods[index]}    专注 +{gain}    − ¥{cost}");
        }
        Yen -= cost;
        return true;
    }

    void Update()
    {
        if (OpenCounter == Counter.None)
        {
            if (Input.GetKeyDown(KeyCode.H)) showHud = !showHud;
            if (Input.GetKeyDown(KeyCode.F6) && TryGetComponent(out Trueno car))
            {
                var next=car.CycleDaylight();
                Notice(next==Trueno.Daylight.Film ? "盛夏映画   1 / 3" :
                       next==Trueno.Daylight.Cel ? "复古赛璐璐   2 / 3" : "山道竞速   3 / 3");
            }
            if (interaction.Busy) return;
            if (Input.GetKeyDown(KeyCode.F)) Open();
            return;
        }
        if (OpenCounter != Nearby() || Input.GetKeyDown(KeyCode.Escape) || Input.GetKeyDown(KeyCode.F))
        {
            Close();
            return;
        }
        for (int index = 0; index < 3; index++)
            if (Input.GetKeyDown(KeyCode.Alpha1 + index)) Purchase(index);
    }

    void OnGUI()
    {
        if (interaction.Busy) return;
        if (!showHud && OpenCounter == Counter.None) return;
        float scale = Mathf.Min(Screen.width / 1280f, Screen.height / 720f);
        if (scale <= 0) return;
        GUI.matrix = Matrix4x4.Scale(new Vector3(scale,scale,1));
        float wide = Screen.width/scale, tall = Screen.height/scale;
        var ink = new Color(.065f,.095f,.12f,.95f);
        var gold = new Color(1f,.79f,.33f);
        var paper = new Color(.97f,.955f,.87f);
        var style = new GUIStyle(GUI.skin.label) { font = font, alignment = TextAnchor.MiddleLeft };
        void Fill(Rect rect, Color color)
        {
            GUI.color = color;
            GUI.DrawTexture(rect, Texture2D.whiteTexture);
            GUI.color = Color.white;
        }
        void TextAt(Rect rect, string text, int size, Color color)
        {
            style.normal.textColor = color;
            style.fontSize = size;
            GUI.Label(rect,text,style);
        }
        var shade = new Color(.06f,.07f,.08f,.79f);
        Fill(new Rect(28,tall-93,304,65),shade);
        Fill(new Rect(28,tall-93,4,65),gold);
        void Gauge(int n,string label,float amount,string reading,Color color)
        {
            float y = tall-87+26*n;
            TextAt(new Rect(42,y,48,26),label,14,paper);
            Fill(new Rect(90,y+10,152,6),new Color(.94f,.92f,.83f,.22f));
            Fill(new Rect(90,y+10,152*Mathf.Clamp01(amount),6),color);
            style.alignment = TextAnchor.MiddleRight;
            TextAt(new Rect(246,y,72,26),reading,15,paper);
            style.alignment = TextAnchor.MiddleLeft;
        }
        Gauge(0,"燃油",Litres/Capacity,$"{Litres:0.0} L",gold);
        Gauge(1,"专注",Focus/100f,Focus.ToString(),new Color(.54f,.82f,.62f));
        Fill(new Rect(wide-193,27,165,43),shade);
        style.alignment = TextAnchor.MiddleCenter;
        TextAt(new Rect(wide-193,27,165,43),$"¥  {Yen:N0}",21,paper);
        style.alignment = TextAnchor.MiddleLeft;
        if (OpenCounter == Counter.None)
        {
            string hint = "";
            if (!interaction.IsOnFoot)
            {
                if (!HasFuel) hint = "燃油耗尽    E  下车";
                else if (chassis.velocity.sqrMagnitude < 1f) hint = "E  下车     V  视角     L  跳灯     O / P  左右车门";
            }
            else
            {
                if (Nearby() == Counter.Market) hint = "F   便利店购物";
                if (Nearby() == Counter.Fuel) hint = "F   自助加油";
                if (interaction.CanEnter) hint += "     E  上车     L  跳灯     O / P  左右车门";
            }
            if (Time.unscaledTime < messageUntil) hint = message;
            if (hint.Length > 0)
            {
                style.fontSize = 18;
                float width = Mathf.Max(106,style.CalcSize(new GUIContent(hint.Trim())).x+32);
                var prompt = new Rect(28,tall-143,width,39);
                Fill(prompt,shade);
                TextAt(new Rect(prompt.x+14,prompt.y,width-17,39),hint.Trim(),18,paper);
            }
            if (!interaction.IsOnFoot)
            {
                style.alignment = TextAnchor.MiddleRight;
                var speed = Mathf.RoundToInt(chassis.velocity.magnitude * 3.6f);
                var dial = new Rect(wide-190,tall-83,162,55);
                Fill(dial,shade);
                TextAt(new Rect(dial.x,dial.y,82,55),speed.ToString(),30,paper);
                TextAt(new Rect(dial.x+86,dial.y+4,58,51),"km/h",16,gold);
            }
            return;
        }

        float left = wide-480, top = tall/2-178;
        bool shop = OpenCounter == Counter.Market;
        Fill(new Rect(left,top,446,356),ink);
        Fill(new Rect(left,top,446,6),shop ? new Color(.29f,.77f,.53f) : gold);
        TextAt(new Rect(left+24,top+18,410,47),shop ? "山麓便利店" : "山麓加油站",28,paper);
        TextAt(new Rect(left+24,top+65,400,28),shop ? "购买后立即恢复专注" : $"普通汽油    ¥{YenPerLitre} / L",16,gold);
        for (int index = 0; index < 3; index++)
        {
            Rect row = new Rect(left+24,top+109+index*53,398,46);
            string label = shop ? $"{goods[index]}     +{boost[index]}" :
                index == 2 ? $"加满    {Dispense(index):0.00} L" : $"加油    {Dispense(index):0.00} L";
            Fill(row,row.Contains(Event.current.mousePosition) ? gold : paper);
            TextAt(new Rect(row.x+12,row.y,277,46),$"[{index+1}]   {label}",18,ink);
            TextAt(new Rect(row.x+298,row.y,98,46),$"¥ {Cost(index)}",18,ink);
            if (GUI.Button(row,GUIContent.none,GUIStyle.none)) Purchase(index);
        }
        TextAt(new Rect(left+24,top+275,408,30),Time.unscaledTime < messageUntil ? message : "按 1 / 2 / 3 或点击购买",17,gold);
        TextAt(new Rect(left+24,top+312,400,27),"F  /  Esc    离开",16,paper);
    }
}
