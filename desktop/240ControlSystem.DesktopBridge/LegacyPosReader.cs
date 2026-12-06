using System.Data;
using System.Data.OleDb;
using System.Diagnostics;
using System.Globalization;
using System.Text;

namespace ControlSystem240.DesktopBridge;

internal sealed class LegacyPosReader
{
    private readonly string _dataCab;
    private readonly string _workDir;
    private static readonly CultureInfo LocalCulture = CultureInfo.GetCultureInfo("es-ES");

    public LegacyPosReader(string dataCab)
    {
        _dataCab = Path.GetFullPath(dataCab);
        _workDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ControlSystem240", "qdriver");
        if (!File.Exists(_dataCab)) throw new FileNotFoundException("No existe el data.CAB seleccionado.", _dataCab);
        Directory.CreateDirectory(_workDir);
    }

    public PullResult PullSales(int departmentId, int[] selectedCajaIds, CancellationToken cancellationToken)
    {
        if (departmentId <= 0 || selectedCajaIds.Length == 0) throw new InvalidOperationException("Departamento o selección de cajas no válida.");
        var cajas = ReadCajas(departmentId, selectedCajaIds);
        if (cajas.Count != selectedCajaIds.Distinct().Count())
            throw new InvalidOperationException("Una o más cajas seleccionadas no pertenecen al departamento o no existen en RedCajas.");

        var totals = new Dictionary<string, ItemAccumulator>(StringComparer.OrdinalIgnoreCase);
        decimal cash = 0m, transfer = 0m;
        var sources = new List<CajaResult>();
        foreach (var caja in cajas)
        {
            cancellationToken.ThrowIfCancellationRequested();
            CajaResult result = string.Equals(caja.Type, "Optima", StringComparison.OrdinalIgnoreCase)
                ? ReadOptimaCaja(caja, cancellationToken)
                : ReadAccessCaja(caja);
            sources.Add(result);
            cash += result.Cash;
            transfer += result.Transfer;
            foreach (var item in result.Items)
            {
                if (!totals.TryGetValue(item.Code, out var current))
                    totals[item.Code] = new ItemAccumulator(item.Quantity, item.UnitPrice);
                else
                    totals[item.Code] = current with { Quantity = current.Quantity + item.Quantity };
            }
        }
        var recipePrices = ReadRecipePrices();
        var items = totals.OrderBy(x => x.Key, StringComparer.OrdinalIgnoreCase)
            .Select(x => new PulledItem(x.Key, decimal.Round(x.Value.Quantity, 4),
                x.Value.UnitPrice > 0 ? x.Value.UnitPrice : recipePrices.GetValueOrDefault(x.Key))).ToArray();
        var unresolved = items.Where(x => x.UnitPrice <= 0).Select(x => x.Code).ToArray();
        if (unresolved.Length > 0)
            throw new InvalidOperationException("No se encontró PVenta en CartasTecnicas para los códigos: " + string.Join(", ", unresolved.Take(25)));
        var invalidQuantities = items.Where(x => x.Quantity <= 0).Select(x => x.Code).ToArray();
        if (invalidQuantities.Length > 0)
            throw new InvalidOperationException("Hay códigos con cantidad neta no positiva (ventas/devoluciones): " + string.Join(", ", invalidQuantities.Take(25)) + ". Revise los vales y devoluciones en la caja antes de importar.");
        var gross = items.Sum(x => x.Quantity * x.UnitPrice);
        if (items.Length == 0 || gross <= 0) throw new InvalidOperationException("No hay ventas positivas en las cajas seleccionadas.");
        if (cash + transfer <= 0) cash = gross;
        if (cash + transfer > gross + 0.01m) throw new InvalidOperationException("Los pagos de las cajas superan el importe calculado de los artículos.");
        if (cash + transfer < gross - 0.01m) transfer += gross - cash - transfer;
        return new PullResult(DateTime.Today.ToString("yyyy-MM-dd"), cash, transfer, sources.FirstOrDefault(x => !string.IsNullOrWhiteSpace(x.Cashier))?.Cashier ?? "",
            items, sources);
    }

    private Dictionary<string, decimal> ReadRecipePrices()
    {
        using var connection = OpenAccess(_dataCab);
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT Codigo, PVenta FROM CartasTecnicas WHERE Activa=True";
        using var reader = command.ExecuteReader();
        var prices = new Dictionary<string, decimal>(StringComparer.OrdinalIgnoreCase);
        while (reader.Read())
        {
            var code = Convert.ToString(reader["Codigo"])?.Trim() ?? "";
            if (code.Length > 0) prices[code] = ToDecimal(reader["PVenta"]);
        }
        return prices;
    }

    private List<Caja> ReadCajas(int departmentId, int[] ids)
    {
        using var connection = OpenAccess(_dataCab);
        var placeholders = string.Join(",", ids.Select((_, i) => "@p" + i));
        using var command = connection.CreateCommand();
        command.CommandText = $"SELECT IdCaja,[No],IP,Tipo,Departamento FROM RedCajas WHERE Departamento=? AND IdCaja IN ({placeholders}) ORDER BY [No]";
        command.Parameters.AddWithValue("@department", departmentId);
        foreach (var id in ids) command.Parameters.AddWithValue("@id" + id, id);
        using var reader = command.ExecuteReader();
        var list = new List<Caja>();
        while (reader.Read())
            list.Add(new Caja(Convert.ToInt32(reader["IdCaja"]), Convert.ToString(reader["No"]) ?? "",
                Convert.ToString(reader["IP"]) ?? "", Convert.ToString(reader["Tipo"]) ?? "",
                Convert.ToInt32(reader["Departamento"])));
        return list;
    }

    private CajaResult ReadAccessCaja(Caja caja)
    {
        var path = ResolvePosPath(caja.Ip);
        if (!File.Exists(path)) throw new FileNotFoundException($"No se encuentra pos.cab para la caja {caja.Number}: {path}");
        using var connection = OpenAccess(path);
        var items = new Dictionary<string, ItemAccumulator>(StringComparer.OrdinalIgnoreCase);
        using (var cmd = connection.CreateCommand())
        {
            cmd.CommandText = "SELECT Codigo, Sum(Cantidad) AS Cantidad, PVenta FROM POS_Detalle GROUP BY Codigo, PVenta HAVING Sum(Cantidad)>0";
            using var r = cmd.ExecuteReader();
            while (r.Read()) Add(items, Convert.ToString(r["Codigo"])!, ToDecimal(r["Cantidad"]), ToDecimal(r["PVenta"]));
        }
        using (var cmd = connection.CreateCommand())
        {
            cmd.CommandText = "SELECT Codigo, Sum(Cantidad) AS Cantidad, PVenta FROM POS_Devolucion2_Detalles GROUP BY Codigo, PVenta HAVING Sum(Cantidad)>0";
            using var r = cmd.ExecuteReader();
            while (r.Read()) Add(items, Convert.ToString(r["Codigo"])!, -ToDecimal(r["Cantidad"]), ToDecimal(r["PVenta"]));
        }
        var cash = Sum(connection, "SELECT Sum(TotalEfectivo) FROM POS");
        var transfer = Sum(connection, "SELECT Sum(TotalTransferencia) FROM POS");
        cash -= Sum(connection, "SELECT Sum(TotalEfectivo) FROM POS_Devolucion2");
        transfer -= Sum(connection, "SELECT Sum(TotalTransferencia) FROM POS_Devolucion2");
        var cashier = Convert.ToString(TryScalar(connection, "SELECT TOP 1 Cajero FROM Config")) ?? "";
        return new CajaResult(caja.Number, "Access POS", cash, transfer, cashier, items.Select(x => new PulledItem(x.Key, x.Value.Quantity, x.Value.UnitPrice)).ToArray());
    }

    private CajaResult ReadOptimaCaja(Caja caja, CancellationToken cancellationToken)
    {
        using var data = OpenAccess(_dataCab);
        using var query = data.CreateCommand();
        query.CommandText = "SELECT [text] FROM HalaVenta ORDER BY Id";
        var lines = new List<string>();
        using (var r = query.ExecuteReader()) while (r.Read()) lines.Add(Convert.ToString(r[0]) ?? "");
        if (lines.Count < 16) throw new InvalidOperationException("La tabla HalaVenta no contiene las 16 instrucciones originales.");
        var inFile = Path.Combine(_workDir, "in.txt");
        var inTransferFile = Path.Combine(_workDir, "inT.txt");
        var cmdFile = Path.Combine(_workDir, "in.cmd");
        File.Delete(inFile); File.Delete(inTransferFile); File.Delete(cmdFile);
        using (var writer = new StreamWriter(cmdFile, false, Encoding.GetEncoding(1252)))
        {
            for (var i = 0; i < 16; i++)
            {
                var line = lines[i];
                if (i == 5) line += caja.Ip;
                else if (i == 7 || i == 12) line += caja.Number;
                else if (i == 8) line += inFile;
                else if (i == 13) line += inTransferFile;
                writer.WriteLine(line);
            }
        }
        var qdriver = Path.Combine(AppContext.BaseDirectory, "qdriver.exe");
        if (!File.Exists(qdriver)) throw new FileNotFoundException("Falta qdriver.exe. Copie el ejecutable original junto al puente de escritorio.", qdriver);
        using (var process = Process.Start(new ProcessStartInfo(qdriver, "in.cmd") { WorkingDirectory = _workDir, UseShellExecute = false, CreateNoWindow = true })
               ?? throw new InvalidOperationException("No se pudo iniciar qdriver.exe."))
        {
            if (!process.WaitForExit(45000))
            {
                try { process.Kill(true); } catch { }
                throw new TimeoutException($"La caja {caja.Number} no respondió a tiempo.");
            }
            if (process.ExitCode != 0) throw new InvalidOperationException($"qdriver.exe terminó con código {process.ExitCode} en la caja {caja.Number}.");
        }
        cancellationToken.ThrowIfCancellationRequested();
        var items = File.Exists(inFile) ? ParseOptimaItems(inFile) : new List<PulledItem>();
        var cash = File.Exists(inTransferFile) ? ParseOptimaCash(inTransferFile) : 0m;
        return new CajaResult(caja.Number, "Optima", cash, 0m, "", items);
    }

    private static List<PulledItem> ParseOptimaItems(string path)
    {
        var result = new Dictionary<string, ItemAccumulator>(StringComparer.OrdinalIgnoreCase);
        using var reader = new StreamReader(path, Encoding.GetEncoding(1252), true);
        _ = reader.ReadLine();
        while (!reader.EndOfStream)
        {
            var line = reader.ReadLine() ?? "";
            if (line.StartsWith("0;0;0;0", StringComparison.Ordinal)) break;
            var first = line.IndexOf(';', 8);
            if (line.Length < 9 || first < 0) continue;
            var code = line.Substring(8, first - 8);
            var quote = line.IndexOf('"');
            var second = quote < 0 ? -1 : line.IndexOf(';', quote);
            if (second < 0 || second + 2 >= line.Length) continue;
            var end = line.IndexOf(';', second + 2);
            if (end < 0) end = line.Length;
            if (!TryDecimal(line.Substring(second + 2, end - second - 2), out var quantity)) continue;
            code = code.Length > 6 ? code[^6..] : code.PadLeft(6, '0');
            Add(result, code, quantity, 0m);
        }
        return result.Select(x => new PulledItem(x.Key, x.Value.Quantity, x.Value.UnitPrice)).ToList();
    }

    private static decimal ParseOptimaCash(string path)
    {
        var lines = File.ReadAllLines(path, Encoding.GetEncoding(1252));
        var line = lines.Skip(1).FirstOrDefault(x => x.Contains("efectivo", StringComparison.OrdinalIgnoreCase));
        if (line is null) return 0m;
        var index = line.IndexOf("efectivo", StringComparison.OrdinalIgnoreCase) + 10;
        var parts = line[index..].Split(';', StringSplitOptions.RemoveEmptyEntries);
        return parts.Length > 1 && TryDecimal(parts[1].Replace(",", ""), out var amount) ? amount : 0m;
    }

    private static string ResolvePosPath(string value)
    {
        var normalized = value.Trim().TrimEnd('\\');
        if (File.Exists(normalized)) return normalized;
        if (Directory.Exists(normalized)) return Path.Combine(normalized, "pos.cab");
        return Path.Combine(normalized, "pos.cab");
    }

    private static OleDbConnection OpenAccess(string path)
    {
        var connection = new OleDbConnection($"Provider=Microsoft.ACE.OLEDB.12.0;Data Source={path};Persist Security Info=False;");
        connection.Open();
        return connection;
    }

    private static decimal Sum(OleDbConnection connection, string sql)
    {
        var value = TryScalar(connection, sql);
        return value is null or DBNull ? 0m : ToDecimal(value);
    }

    private static object? TryScalar(OleDbConnection connection, string sql)
    {
        try { using var command = connection.CreateCommand(); command.CommandText = sql; return command.ExecuteScalar(); }
        catch (OleDbException) { return null; }
    }

    private static decimal ToDecimal(object? value)
    {
        if (value is null or DBNull) return 0m;
        if (decimal.TryParse(Convert.ToString(value, CultureInfo.InvariantCulture), NumberStyles.Any, CultureInfo.InvariantCulture, out var invariant)) return invariant;
        return decimal.TryParse(Convert.ToString(value, CultureInfo.CurrentCulture), NumberStyles.Any, CultureInfo.CurrentCulture, out var local) ? local : 0m;
    }

    private static bool TryDecimal(string value, out decimal result) =>
        decimal.TryParse(value.Trim(), NumberStyles.Any, CultureInfo.CurrentCulture, out result) ||
        decimal.TryParse(value.Trim(), NumberStyles.Any, CultureInfo.InvariantCulture, out result);

    private static void Add(Dictionary<string, ItemAccumulator> items, string code, decimal quantity, decimal price)
    {
        code = code.Trim();
        if (code.Length == 0 || quantity == 0) return;
        if (!items.TryGetValue(code, out var current)) items[code] = new ItemAccumulator(quantity, price);
        else items[code] = current with { Quantity = current.Quantity + quantity, UnitPrice = current.UnitPrice == 0 ? price : current.UnitPrice };
    }

    private sealed record Caja(int Id, string Number, string Ip, string Type, int Department);
    private sealed record ItemAccumulator(decimal Quantity, decimal UnitPrice);
    internal sealed record PulledItem(string Code, decimal Quantity, decimal UnitPrice);
    internal sealed record CajaResult(string Caja, string Type, decimal Cash, decimal Transfer, string Cashier, IReadOnlyList<PulledItem> Items);
    internal sealed record PullResult(string Date, decimal TotalCash, decimal TotalTransfer, string Cashier,
        IReadOnlyList<PulledItem> Items, IReadOnlyList<CajaResult> Sources);
}
