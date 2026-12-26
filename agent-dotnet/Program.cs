using System.Diagnostics;
using System.Drawing.Imaging;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;

Application.SetHighDpiMode(HighDpiMode.PerMonitorV2);
Application.EnableVisualStyles();
var thread = new Thread(() => Application.Run(new AgentForm()));
thread.SetApartmentState(ApartmentState.STA);
thread.Start();
thread.Join();

class AgentForm : Form
{
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr window, StringBuilder text, int max);

    static readonly string[] Restricted = { "whatsapp", "whatsapp.root", "telegram", "discord", "anydesk", "teamviewer", "msedge", "opera", "firefox", "brave" };
    static readonly string Flag = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".secureexam_active");
    readonly TextBox server = new() { Text = "http://127.0.0.1:8000" }, email = new(), password = new() { UseSystemPasswordChar = true };
    readonly Button signIn = new() { Text = "Sign in", Height = 34 };
    readonly Label status = new() { Text = "Sign in as the student", Height = 70 };
    readonly Dictionary<string, DateTime> warned = new();
    HttpClient api;
    string session, lastOther;
    HashSet<string> drives = new();

    public AgentForm()
    {
        Text = "SecureExam Agent (.NET)";
        ClientSize = new Size(340, 280);
        TopMost = true;
        MaximizeBox = false;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        var panel = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.TopDown, Padding = new Padding(12) };
        foreach (var (name, box) in new[] { ("Server address", server), ("Student email", email), ("Password", password) })
        {
            box.Width = 300;
            panel.Controls.Add(new Label { Text = name, AutoSize = true });
            panel.Controls.Add(box);
        }
        signIn.Width = status.Width = 300;
        panel.Controls.Add(signIn);
        panel.Controls.Add(status);
        Controls.Add(panel);
        AcceptButton = signIn;
        signIn.Click += async (_, _) => await SignIn();
        FormClosed += (_, _) => File.Delete(Flag);
    }

    async Task SignIn()
    {
        try
        {
            signIn.Enabled = false;
            api = new HttpClient { BaseAddress = new Uri(server.Text.Trim().TrimEnd('/') + "/api/"), Timeout = TimeSpan.FromSeconds(15) };
            var reply = await api.PostAsJsonAsync("auth/login", new { email = email.Text.Trim(), password = password.Text });
            reply.EnsureSuccessStatusCode();
            var json = await reply.Content.ReadFromJsonAsync<JsonElement>();
            api.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", json.GetProperty("token").GetString());
            password.Clear();
        }
        catch (Exception e) { status.Text = "Sign in failed: " + e.Message; signIn.Enabled = true; return; }
        while (!IsDisposed)
        {
            try { await Tick(); }
            catch (Exception e) { status.Text = "Connection problem: " + e.Message; }
            await Task.Delay(1000);
        }
    }

    async Task Send(string type, string detail) =>
        (await api.PostAsJsonAsync($"my/sessions/{session}/events", new { event_type = type, detail })).EnsureSuccessStatusCode();

    async Task Tick()
    {
        var state = await api.GetFromJsonAsync<JsonElement>("agent/state?device=" + Uri.EscapeDataString(Environment.MachineName));
        var sid = state.GetProperty("session_id").GetString();
        if (sid != session) { session = sid; drives = new(); warned.Clear(); lastOther = null; }
        if (sid == null)
        {
            File.Delete(Flag);
            status.ForeColor = Color.Black;
            status.Text = "Not monitoring (no active examination)";
            return;
        }
        File.WriteAllText(Flag, "");
        var live = state.GetProperty("live").GetBoolean();
        status.ForeColor = Color.Red;
        status.Text = live ? "SCREEN CAPTURE ON until your teacher stops it" : "MONITORING ACTIVE: apps, USB storage, teacher screenshots";

        var now = DriveInfo.GetDrives().Where(d => d.DriveType == DriveType.Removable).Select(d => d.Name).ToHashSet();
        foreach (var d in now.Except(drives)) await Send("USB_CONNECTED", d);
        foreach (var d in drives.Except(now)) await Send("USB_REMOVED", d);
        drives = now;

        foreach (var name in Restricted)
        {
            var running = Process.GetProcessesByName(name);
            if (running.Length == 0) { warned.Remove(name); continue; }
            warned.TryAdd(name, DateTime.UtcNow);
            var left = 10 - (int)(DateTime.UtcNow - warned[name]).TotalSeconds;
            if (left > 0) { status.Text = $"{name} is not allowed. Save your work. Closing in {left} s."; WindowState = FormWindowState.Normal; continue; }
            var closed = true;
            foreach (var p in running) { try { p.Kill(true); } catch { closed = false; } }
            await Send("RESTRICTED_APP", (closed ? "closed " : "could not close ") + name);
            warned.Remove(name);
        }

        var other = Outside(state.GetProperty("mode").GetString());
        if (other != null && other != lastOther) await Send("APP_SWITCH", other);
        lastOther = other;

        foreach (var shot in state.GetProperty("shots").EnumerateArray().Take(1))
        {
            var id = shot.GetString();
            (await api.PostAsync($"agent/screenshots/{id}/accepted", null)).EnsureSuccessStatusCode();
            WindowState = FormWindowState.Normal;
            if (!live && !state.GetProperty("instant").GetBoolean())
            {
                status.Text = "Your teacher requested a screenshot. Capturing your screen now.";
                await Task.Delay(1000);
                WindowState = FormWindowState.Minimized;
                await Task.Delay(500);
            }
            var area = Screen.PrimaryScreen.Bounds;
            using var image = new Bitmap(area.Width, area.Height);
            using (var g = Graphics.FromImage(image)) g.CopyFromScreen(area.Location, Point.Empty, area.Size);
            using var stream = new MemoryStream();
            image.Save(stream, ImageFormat.Png);
            (await api.PostAsync($"agent/screenshots/{id}", new ByteArrayContent(stream.ToArray()))).EnsureSuccessStatusCode();
            WindowState = FormWindowState.Normal;
        }
    }

    string Outside(string mode)
    {
        var window = GetForegroundWindow();
        GetWindowThreadProcessId(window, out var pid);
        if (pid == 0 || pid == Environment.ProcessId) return null;
        string name;
        try { name = Process.GetProcessById((int)pid).ProcessName.ToLowerInvariant(); } catch { return null; }
        if (name == "explorer") return null;
        var title = new StringBuilder(300);
        GetWindowText(window, title, 300);
        if (name == "chrome") return title.ToString().Contains("SecureExam") ? null : "another Chrome tab or window";
        return mode == "practical" && name == "code" ? null : name;
    }
}
