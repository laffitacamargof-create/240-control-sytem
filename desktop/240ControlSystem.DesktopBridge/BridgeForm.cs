using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text.Json;

namespace ControlSystem240.DesktopBridge;

internal sealed class BridgeForm : Form
{
    private readonly TextBox _server = new() { Width = 440, Text = "" };
    private readonly TextBox _token = new() { Width = 440, UseSystemPasswordChar = true };
    private readonly TextBox _cab = new() { Width = 360 };
    private readonly Button _browse = new() { Text = "Buscar data.CAB" };
    private readonly Button _start = new() { Text = "Iniciar puente", Width = 140 };
    private readonly Button _stop = new() { Text = "Detener", Width = 100, Enabled = false };
    private readonly Label _status = new() { AutoSize = true, Text = "Sin conectar" };
    private readonly CancellationTokenSource _closing = new();
    private CancellationTokenSource? _worker;
    private readonly string _settingsPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "ControlSystem240", "desktop-bridge.json");

    public BridgeForm()
    {
        Text = "240 Control System — Puente de escritorio";
        Width = 560;
        Height = 300;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;

        var layout = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(16), ColumnCount = 2, RowCount = 6 };
        layout.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 100));
        layout.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        AddRow(layout, 0, "Servidor", _server);
        AddRow(layout, 1, "Token", _token);
        var cabPanel = new FlowLayoutPanel { Dock = DockStyle.Fill, WrapContents = false };
        cabPanel.Controls.Add(_cab);
        cabPanel.Controls.Add(_browse);
        AddRow(layout, 2, "Archivo CAB", cabPanel);
        var buttons = new FlowLayoutPanel { Dock = DockStyle.Fill };
        buttons.Controls.Add(_start);
        buttons.Controls.Add(_stop);
        AddRow(layout, 3, "Control", buttons);
        AddRow(layout, 4, "Estado", _status);
        var note = new Label { AutoSize = true, MaximumSize = new Size(420, 0),
            Text = "Mantenga este equipo encendido y conectado a la red de las cajas. El token se guarda cifrado para el usuario actual de Windows." };
        AddRow(layout, 5, "Nota", note);
        Controls.Add(layout);

        _browse.Click += (_, _) => BrowseCab();
        _start.Click += async (_, _) => await StartBridgeAsync();
        _stop.Click += (_, _) => StopBridge();
        LoadSettings();
        FormClosing += (_, _) => { StopBridge(); _closing.Cancel(); };
    }

    private static void AddRow(TableLayoutPanel panel, int row, string label, Control control)
    {
        panel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        panel.Controls.Add(new Label { Text = label, AutoSize = true, Anchor = AnchorStyles.Left, Padding = new Padding(0, 7, 0, 0) }, 0, row);
        control.Anchor = AnchorStyles.Left | AnchorStyles.Right;
        panel.Controls.Add(control, 1, row);
    }

    private void BrowseCab()
    {
        using var dialog = new OpenFileDialog { Filter = "Base Access (*.CAB;*.mdb)|*.CAB;*.mdb|Todos los archivos (*.*)|*.*", Title = "Seleccione el data.CAB de la instalación" };
        if (dialog.ShowDialog(this) == DialogResult.OK) _cab.Text = dialog.FileName;
    }

    private void LoadSettings()
    {
        try
        {
            if (!File.Exists(_settingsPath)) return;
            var settings = JsonSerializer.Deserialize<BridgeSettings>(File.ReadAllText(_settingsPath));
            if (settings is null) return;
            _server.Text = settings.Server;
            _cab.Text = settings.CabPath;
            if (!string.IsNullOrWhiteSpace(settings.ProtectedToken))
            {
                var encrypted = Convert.FromBase64String(settings.ProtectedToken);
                _token.Text = System.Text.Encoding.UTF8.GetString(ProtectedData.Unprotect(encrypted, null, DataProtectionScope.CurrentUser));
            }
        }
        catch { _status.Text = "No se pudieron restaurar los ajustes guardados."; }
    }

    private void SaveSettings()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(_settingsPath)!);
        var encrypted = ProtectedData.Protect(System.Text.Encoding.UTF8.GetBytes(_token.Text.Trim()), null, DataProtectionScope.CurrentUser);
        File.WriteAllText(_settingsPath, JsonSerializer.Serialize(new BridgeSettings(_server.Text.Trim(), _cab.Text.Trim(), Convert.ToBase64String(encrypted))));
    }

    private async Task StartBridgeAsync()
    {
        if (!Uri.TryCreate(_server.Text.Trim(), UriKind.Absolute, out var server) || server.Scheme != Uri.UriSchemeHttps)
        {
            MessageBox.Show(this, "Use la dirección HTTPS de la plataforma.", "Servidor no válido", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        if (string.IsNullOrWhiteSpace(_token.Text) || !File.Exists(_cab.Text))
        {
            MessageBox.Show(this, "Indique el token de sincronización y una ruta data.CAB válida.", "Faltan datos", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        try
        {
            using var test = new HttpClient();
            test.DefaultRequestHeaders.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", _token.Text.Trim());
            using var response = await test.GetAsync(new Uri(server, "/api/desktop/bridge/agent/ping"));
            if (!response.IsSuccessStatusCode) throw new InvalidOperationException($"El servidor rechazó el token ({(int)response.StatusCode}).");
            SaveSettings();
            var token = _token.Text.Trim();
            var cabPath = _cab.Text.Trim();
            _worker = CancellationTokenSource.CreateLinkedTokenSource(_closing.Token);
            _start.Enabled = false;
            _stop.Enabled = true;
            _status.Text = "Conectado. Esperando solicitudes…";
            _ = Task.Run(() => RunLoopAsync(server, token, cabPath, _worker.Token));
        }
        catch (Exception ex)
        {
            _status.Text = "Error de conexión";
            MessageBox.Show(this, ex.Message, "No se pudo iniciar el puente", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private void StopBridge()
    {
        _worker?.Cancel();
        _worker?.Dispose();
        _worker = null;
        _start.Enabled = true;
        _stop.Enabled = false;
        _status.Text = "Detenido";
    }

    private async Task RunLoopAsync(Uri server, string token, string cabPath, CancellationToken cancellationToken)
    {
        using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(45) };
        http.DefaultRequestHeaders.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", token);
        var reader = new LegacyPosReader(cabPath);
        while (!cancellationToken.IsCancellationRequested)
        {
            try
            {
                using var response = await http.GetAsync(new Uri(server, "/api/desktop/bridge/agent/commands?limit=2"), cancellationToken);
                response.EnsureSuccessStatusCode();
                using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(cancellationToken));
                var commands = document.RootElement.GetProperty("commands").EnumerateArray().ToArray();
                if (commands.Length == 0)
                {
                    SetStatus("Conectado. Esperando solicitudes…");
                    await Task.Delay(TimeSpan.FromSeconds(4), cancellationToken);
                    continue;
                }
                foreach (var command in commands)
                {
                    cancellationToken.ThrowIfCancellationRequested();
                    var id = command.GetProperty("id").GetString()!;
                    try
                    {
                        var payload = command.GetProperty("payload");
                        var departmentId = payload.GetProperty("department_id").GetInt32();
                        var ids = payload.GetProperty("caja_ids").EnumerateArray().Select(x => x.GetInt32()).ToArray();
                        SetStatus($"Leyendo {ids.Length} caja(s)…");
                        var result = await Task.Run(() => reader.PullSales(departmentId, ids, cancellationToken), cancellationToken);
                        var snapshotSaved = await PostResultAsync(http, server, id,
                            new { status = "completed", result, error = (string?)null }, cancellationToken);
                        SetStatus(snapshotSaved
                            ? $"Lectura completada y guardada: {result.Items.Count} artículo(s)."
                            : "Lectura completada, pero el servidor no confirmó el respaldo remoto. Revise el almacenamiento privado.");
                    }
                    catch (Exception ex)
                    {
                        _ = await PostResultAsync(http, server, id, new { status = "failed", result = new { }, error = ex.Message }, cancellationToken);
                        SetStatus("Una lectura terminó con error.");
                    }
                }
            }
            catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested) { break; }
            catch (Exception ex)
            {
                SetStatus("Sin conexión: " + ex.Message);
                await Task.Delay(TimeSpan.FromSeconds(8), cancellationToken);
            }
        }
    }

    private static async Task<bool> PostResultAsync(HttpClient http, Uri server, string id, object body, CancellationToken ct)
    {
        var jsonOptions = new JsonSerializerOptions(JsonSerializerDefaults.Web)
        {
            PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower
        };
        using var response = await http.PostAsJsonAsync(new Uri(server, $"/api/desktop/bridge/agent/commands/{id}/result"), body, jsonOptions, ct);
        response.EnsureSuccessStatusCode();
        using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(ct));
        return document.RootElement.TryGetProperty("snapshot", out var snapshot)
            && snapshot.TryGetProperty("persisted", out var persisted)
            && persisted.ValueKind == JsonValueKind.True;
    }

    private void SetStatus(string value)
    {
        if (IsDisposed || !IsHandleCreated) return;
        BeginInvoke(new Action(() => _status.Text = value));
    }

    private sealed record BridgeSettings(string Server, string CabPath, string ProtectedToken);
}
