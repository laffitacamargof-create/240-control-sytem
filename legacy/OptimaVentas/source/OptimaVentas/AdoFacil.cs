using System;
using System.Data;
using System.Data.OleDb;
using System.Drawing;
using System.IO;

namespace OptimaVentas;

internal class AdoFacil
{
	public DataTable Tabla;

	private OleDbDataAdapter da;

	private DataRow dr;

	private string sConexion = "Provider=Microsoft.Jet.OLEDB.4.0; Data Source=";

	private string sPath;

	private string sSelecion;

	private bool EsNuevo;

	private int fila;

	public string MDBLocalizacion
	{
		set
		{
			sPath = value;
		}
	}

	public string SelecionSQL
	{
		set
		{
			sSelecion = value;
		}
	}

	public int CantRegistro => Tabla.Rows.Count;

	public int PosicionAcual => fila + 1;

	public bool EsUltimo
	{
		get
		{
			if (fila == Tabla.Rows.Count - 1)
			{
				return true;
			}
			return false;
		}
	}

	public bool EsPrimero
	{
		get
		{
			if (fila == 0)
			{
				return true;
			}
			return false;
		}
	}

	public void Inicializar()
	{
		if (!File.Exists(sPath))
		{
			throw new Exception("No se encuentra el fichero data.cab");
		}
		try
		{
			da = new OleDbDataAdapter(sSelecion, sConexion + sPath + ";Jet OLEDB:Database Password=" + (Environment.GetEnvironmentVariable("OPTIMAVENTAS_DB_PASSWORD") ?? ""));
			OleDbCommandBuilder oleDbCommandBuilder = new OleDbCommandBuilder(da);
			oleDbCommandBuilder.QuotePrefix = "[";
			oleDbCommandBuilder.QuoteSuffix = "]";
			da.MissingSchemaAction = MissingSchemaAction.AddWithKey;
			Tabla = new DataTable();
			da.Fill(Tabla);
			EsNuevo = false;
			fila = 0;
		}
		catch (Exception ex)
		{
			throw new Exception("Error al recuperar los datos:\n" + ex.Message);
		}
	}

	public void Inicializar_NoKey()
	{
		if (!File.Exists(sPath))
		{
			throw new Exception("No se encuentra el fichero data.cab");
		}
		try
		{
			da = new OleDbDataAdapter(sSelecion, sConexion + sPath + ";Jet OLEDB:Database Password=" + (Environment.GetEnvironmentVariable("OPTIMAVENTAS_DB_PASSWORD") ?? ""));
			OleDbCommandBuilder oleDbCommandBuilder = new OleDbCommandBuilder(da);
			oleDbCommandBuilder.QuotePrefix = "[";
			oleDbCommandBuilder.QuoteSuffix = "]";
			da.MissingSchemaAction = MissingSchemaAction.Add;
			Tabla = new DataTable();
			da.Fill(Tabla);
			EsNuevo = false;
			fila = 0;
		}
		catch (Exception ex)
		{
			throw new Exception("Error al recuperar los datos:\n" + ex.Message);
		}
	}

	public string Registro(string columna)
	{
		if (Tabla.Rows.Count == 0)
		{
			throw new Exception("No hay datos que mostrar");
		}
		dr = Tabla.Rows[fila];
		return dr[columna].ToString();
	}

	public string Registro(int indiceColumna)
	{
		if (Tabla.Rows.Count == 0)
		{
			throw new Exception("No hay datos que mostrar");
		}
		dr = Tabla.Rows[fila];
		return dr[indiceColumna].ToString();
	}

	public void Registro(string columna, string valor)
	{
		if (!EsNuevo)
		{
			dr = Tabla.Rows[fila];
		}
		if (valor == "")
		{
			dr[columna] = DBNull.Value;
		}
		else
		{
			dr[columna] = valor;
		}
	}

	public void Registro(int indiceColumna, string valor)
	{
		if (!EsNuevo)
		{
			dr = Tabla.Rows[fila];
		}
		if (valor == "")
		{
			dr[indiceColumna] = DBNull.Value;
		}
		else
		{
			dr[indiceColumna] = valor;
		}
	}

	public Image RegistroImagen(string columna)
	{
		if (Tabla.Rows.Count == 0)
		{
			throw new Exception("No hay datos que mostrar");
		}
		dr = Tabla.Rows[fila];
		if (dr[columna] == DBNull.Value)
		{
			return null;
		}
		MemoryStream stream = new MemoryStream((byte[])dr[columna]);
		return Image.FromStream(stream);
	}

	public void RegistroImagen(string columna, Image imagen)
	{
		if (!EsNuevo)
		{
			dr = Tabla.Rows[fila];
		}
		if (imagen == null)
		{
			dr[columna] = DBNull.Value;
			return;
		}
		string tempFileName = Path.GetTempFileName();
		imagen.Save(tempFileName);
		byte[] value = File.ReadAllBytes(tempFileName);
		dr[columna] = value;
		File.Delete(tempFileName);
	}

	public void Nuevo()
	{
		dr = Tabla.NewRow();
		EsNuevo = true;
	}

	public void Salvar()
	{
		if (EsNuevo)
		{
			EsNuevo = false;
			Tabla.Rows.Add(dr);
		}
		ActualizarCambios();
	}

	public void SalvarMemoria()
	{
		if (EsNuevo)
		{
			EsNuevo = false;
			Tabla.Rows.Add(dr);
		}
	}

	public void ActualizarCambios()
	{
		try
		{
			da.Update(Tabla);
			Tabla.AcceptChanges();
			Tabla = new DataTable();
			da.Fill(Tabla);
			Mover(fila);
		}
		catch (Exception ex)
		{
			throw new Exception("Error: " + ex.Message);
		}
	}

	public void Eliminar()
	{
		if (Tabla.Rows.Count <= 0)
		{
			throw new Exception("No hay datos para borrar");
		}
		dr = Tabla.Rows[fila];
		dr.Delete();
	}

	public void Mover(int Registro)
	{
		if (Registro >= 0 && Registro <= Tabla.Rows.Count - 1)
		{
			fila = Registro;
		}
	}

	public void MoverPrimero()
	{
		fila = 0;
		Mover(fila);
	}

	public void MoverUltimo()
	{
		fila = Tabla.Rows.Count - 1;
		Mover(fila);
	}

	public void MoverAnterior()
	{
		fila--;
		if (fila < 0)
		{
			fila = 0;
		}
		Mover(fila);
	}

	public void MoverSiguiente()
	{
		fila++;
		if (fila > Tabla.Rows.Count - 1)
		{
			fila = Tabla.Rows.Count - 1;
		}
		Mover(fila);
	}
}
