using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Printing;
using System.IO;
using System.Text;
using System.Windows.Forms;
using DevExpress.XtraEditors;

namespace OptimaVentas;

public class POS : Form
{
	private struct VentaSalva(string Codigo, string Producto, decimal Precio, decimal Cantidad)
	{
		public string Codigo = Codigo;

		public string Producto = Producto;

		public decimal Precio = Precio;

		public decimal Cantidad = Cantidad;
	}

	private AdoFacil Ado1 = new AdoFacil();

	private bool Imprimir = true;

	private decimal TotalAPagar = 0m;

	private string ValeEncabezado = "Panaderia Dulceria Trento\n";

	private string ValePieFirma = "ELMUZA SRL";

	private string ValeImprimir = "";

	private string IdVenta = "0";

	private decimal TC = 0m;

	private bool MostrarCantidad = true;

	private string UltimoVale = "";

	private List<VentaSalva> miVentaSalvada = new List<VentaSalva>();

	private IContainer components = null;

	private Panel panel1;

	private Label txtFecha;

	private Label txtHora;

	private Timer timer1;

	private Panel panel2;

	private Label txtEstado;

	private Label txtImporteTotal;

	private DataGridView dataGridView1;

	private TableLayoutPanel tableLayoutPanel1;

	private Panel panel3;

	private Label txtImporte;

	private Label txtCantidad;

	private Label labelF5;

	private Label labelF12;

	private Label labelDEL;

	private Button bTasaCambio;

	private Label txtImporteUSD;

	private Label labelF8;

	private Label labelF1;

	private Label labelF9;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Descripcion;

	private DataGridViewTextBoxColumn Precio;

	private DataGridViewTextBoxColumn PrecioUSD;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	private DataGridViewTextBoxColumn ImporteUSD;

	private Label labelPrinter;

	public POS()
	{
		InitializeComponent();
	}

	private void Form1_Load(object sender, EventArgs e)
	{
		txtFecha.Text = "Hoy es " + DateTime.Now.ToLongDateString();
		txtHora.Text = DateTime.Now.ToLongTimeString();
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Config";
		Ado1.Inicializar();
		TC = Convert.ToDecimal(Ado1.Registro("CambioMoneda"));
		bTasaCambio.Text = "1 USD = " + TC.ToString("c") + " CUP";
		dataGridView1.CurrentCell = dataGridView1.Rows[dataGridView1.Rows.Count - 1].Cells[0];
		Directory.CreateDirectory("CintaAuditora");
		if (File.Exists(Application.StartupPath + "\\config.ini"))
		{
			StreamReader streamReader = new StreamReader(Application.StartupPath + "\\config.ini");
			Imprimir = Convert.ToBoolean(streamReader.ReadLine());
			streamReader.Close();
			if (Imprimir)
			{
				labelPrinter.Text = "Printer: SI";
			}
			else
			{
				labelPrinter.Text = "Printer: NO";
			}
		}
	}

	private void timer1_Tick(object sender, EventArgs e)
	{
		txtHora.Text = DateTime.Now.ToLongTimeString();
	}

	private void dataGridView1_CellValueChanged(object sender, DataGridViewCellEventArgs e)
	{
		if (e.ColumnIndex == 0 && e.RowIndex >= 0 && dataGridView1.Rows[e.RowIndex].Cells["Codigo"].Value != null)
		{
			string text = dataGridView1.Rows[e.RowIndex].Cells["Codigo"].Value.ToString();
			if (text.Length > 6)
			{
				text = text.Substring(text.Length - 6, 6);
			}
			Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas WHERE Codigo='" + text + "' AND Activa=True";
			Ado1.Inicializar();
			if (Ado1.CantRegistro > 0)
			{
				dataGridView1.Rows[e.RowIndex].Cells["Codigo"].Value = text;
				dataGridView1.Rows[e.RowIndex].Cells["Descripcion"].Value = Ado1.Registro("Nombre");
				dataGridView1.Rows[e.RowIndex].Cells["Precio"].Value = Convert.ToDecimal(Ado1.Registro("PVenta"));
				dataGridView1.Rows[e.RowIndex].Cells["PrecioUSD"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Precio"].Value) / TC;
				if (dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value == null)
				{
					dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 1;
				}
			}
			else
			{
				MessageBox.Show("El Código ''" + text + "'' no existe en el clasificador o está desactivado", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
				dataGridView1.Rows.RemoveAt(e.RowIndex);
			}
			CalcularTotal();
		}
		if (e.ColumnIndex == 1 && e.RowIndex >= 0)
		{
			string text2 = dataGridView1.Rows[e.RowIndex].Cells["Descripcion"].Value.ToString();
			Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas WHERE Nombre='" + text2 + "'";
			Ado1.Inicializar();
			if (Ado1.CantRegistro > 0)
			{
				dataGridView1.Rows[e.RowIndex].Cells["Codigo"].Value = Ado1.Registro("Codigo");
				dataGridView1.Rows[e.RowIndex].Cells["Precio"].Value = Convert.ToDecimal(Ado1.Registro("PVenta"));
				dataGridView1.Rows[e.RowIndex].Cells["PrecioUSD"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Precio"].Value) / TC;
				if (dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value == null)
				{
					if (MostrarCantidad)
					{
						POS_Cantidad pOS_Cantidad = new POS_Cantidad();
						if (pOS_Cantidad.ShowDialog() == DialogResult.OK)
						{
							dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = ((BaseEdit)pOS_Cantidad.txtCantidad).EditValue;
						}
						else
						{
							dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 1;
						}
					}
					else
					{
						dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 1;
					}
				}
			}
			CalcularTotal();
		}
		if (dataGridView1.Rows.Count <= 0 || e.RowIndex < 0 || e.ColumnIndex != 4 || e.RowIndex < 0)
		{
			return;
		}
		try
		{
			dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = Math.Round(Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value), 4);
			if (txtEstado.Text == "Devolución")
			{
				if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value) < 0m)
				{
					MessageBox.Show("La Cantidad no puede ser menor que cero", "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
					dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 0;
				}
			}
			else if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value) <= 0m)
			{
				MessageBox.Show("La Cantidad no puede ser menor ni igual a cero", "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 1;
			}
			CalcularTotal();
		}
		catch (Exception ex)
		{
			MessageBox.Show(ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
			if (txtEstado.Text == "Devolución")
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 0;
			}
			else
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 1;
			}
		}
	}

	private void CalcularTotal()
	{
		TotalAPagar = 0m;
		decimal num = 0m;
		int num2 = 0;
		if (txtEstado.Text != "Devolución")
		{
			num2 = 1;
		}
		for (int i = 0; i < dataGridView1.Rows.Count - num2; i++)
		{
			dataGridView1.Rows[i].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["Precio"].Value) * Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
			dataGridView1.Rows[i].Cells["ImporteUSD"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["PrecioUSD"].Value) * Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
			TotalAPagar += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value);
			num += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
		}
		txtImporte.Text = TotalAPagar.ToString("c");
		txtImporteUSD.Text = (TotalAPagar / TC).ToString("c");
		txtImporteTotal.Text = txtImporte.Text + " CUP  ó  " + txtImporteUSD.Text + " USD";
		txtCantidad.Text = num.ToString();
	}

	private void dataGridView1_KeyDown(object sender, KeyEventArgs e)
	{
		if (dataGridView1.Rows.Count <= 1 || e.KeyCode != Keys.Return || dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex].Cells["Codigo"].Value != null)
		{
			return;
		}
		string text;
		if (txtEstado.Text == "Nueva Venta")
		{
			txtEstado.Text = "Cerrando Venta";
			text = "";
			FinalizarVale finalizarVale = new FinalizarVale(TotalAPagar, TC);
			if (finalizarVale.ShowDialog() == DialogResult.OK)
			{
				Ado1.SelecionSQL = "SELECT MAX(IdVenta) AS Ultimo FROM POS";
				Ado1.Inicializar();
				string text2 = "1";
				if (Ado1.Registro(0) != "")
				{
					text2 = (Convert.ToInt32(Ado1.Registro(0)) + 1).ToString();
				}
				Ado1.SelecionSQL = "SELECT * FROM POS WHERE IdVenta=0";
				Ado1.Inicializar();
				Ado1.Nuevo();
				Ado1.Registro("IdVenta", text2);
				Ado1.Registro("Fecha", DateTime.Now.ToString());
				Ado1.Registro("TotalEfectivo", (Convert.ToDecimal(((BaseEdit)finalizarVale.txtEfectivo).EditValue) - Convert.ToDecimal(((BaseEdit)finalizarVale.txtCambio).EditValue)).ToString());
				Ado1.Registro("TotalTransferencia", ((BaseEdit)finalizarVale.txtTransferencia).EditValue.ToString());
				Ado1.Salvar();
				Ado1.SelecionSQL = "SELECT * FROM POS_Detalle WHERE IdVenta=0";
				Ado1.Inicializar();
				for (int i = 0; i < dataGridView1.Rows.Count; i++)
				{
					if (dataGridView1.Rows[i].Cells["Codigo"].Value != null)
					{
						if (finalizarVale.checkEditCuentaCasa.Checked)
						{
							dataGridView1.Rows[i].Cells["Precio"].Value = 0;
							dataGridView1.Rows[i].Cells["Importe"].Value = 0;
						}
						Ado1.Nuevo();
						Ado1.Registro("IdVenta", text2);
						Ado1.Registro("Codigo", dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
						Ado1.Registro("PVenta", dataGridView1.Rows[i].Cells["Precio"].Value.ToString());
						Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
						Ado1.SalvarMemoria();
						string text3 = text;
						text = text3 + dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString() + " - " + dataGridView1.Rows[i].Cells["Descripcion"].Value.ToString().Substring(0, Math.Min(20, dataGridView1.Rows[i].Cells["Descripcion"].Value.ToString().Length)) + " " + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value).ToString("c") + "\n";
					}
				}
				Ado1.ActualizarCambios();
				StreamWriter streamWriter = new StreamWriter(Application.StartupPath + "\\CintaAuditora\\" + DateTime.Today.ToShortDateString().Replace("/", "-") + ".txt", append: true, Encoding.Default);
				streamWriter.WriteLine("- VALE NUEVO -");
				streamWriter.WriteLine(DateTime.Now.ToString());
				streamWriter.WriteLine("Vale # " + text2);
				streamWriter.WriteLine(txtCantidad.Text + " Artículo(s)");
				for (int i = 0; i < dataGridView1.Rows.Count; i++)
				{
					if (dataGridView1.Rows[i].Cells["Codigo"].Value != null)
					{
						streamWriter.WriteLine("#" + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
						streamWriter.WriteLine(dataGridView1.Rows[i].Cells["Descripcion"].Value.ToString().Substring(0, Math.Min(20, dataGridView1.Rows[i].Cells["Descripcion"].Value.ToString().Length)));
						streamWriter.WriteLine("Precio: " + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Precio"].Value).ToString("c"));
						streamWriter.WriteLine("Cantidad: " + dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
						streamWriter.WriteLine("Importe: " + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value).ToString("c"));
						streamWriter.WriteLine("-------------------------");
					}
				}
				if (finalizarVale.checkEditCuentaCasa.Checked)
				{
					streamWriter.WriteLine("IMPORTE TOTAL: 0 - Cuenta Casa");
				}
				else
				{
					streamWriter.WriteLine("IMPORTE TOTAL: " + txtImporteTotal.Text);
				}
				streamWriter.WriteLine("Pagado en Efectivo: " + Convert.ToDecimal(((BaseEdit)finalizarVale.txtEfectivo).EditValue).ToString("c"));
				streamWriter.WriteLine("Pagado en Transfer: " + Convert.ToDecimal(((BaseEdit)finalizarVale.txtTransferencia).EditValue).ToString("c"));
				streamWriter.WriteLine("Vuelto: " + Convert.ToDecimal(((BaseEdit)finalizarVale.txtCambio).EditValue).ToString("c"));
				streamWriter.WriteLine("- FIN VALE -");
				streamWriter.WriteLine("");
				streamWriter.Close();
				ValeImprimir = ValeEncabezado;
				ValeImprimir = ValeImprimir + "Vale # " + text2 + "\n";
				ValeImprimir = ValeImprimir + DateTime.Now.ToString() + "\n\n";
				ValeImprimir = ValeImprimir + text + "\n";
				if (finalizarVale.checkEditCuentaCasa.Checked)
				{
					ValeImprimir += "TOTAL:\t$0.00\n";
				}
				else
				{
					ValeImprimir = ValeImprimir + "TOTAL:\t" + txtImporte.Text + "\n";
				}
				ValeImprimir = ValeImprimir + "Efectivo:\t" + Convert.ToDecimal(((BaseEdit)finalizarVale.txtEfectivo).EditValue).ToString("c") + "\n";
				ValeImprimir = ValeImprimir + "Transfer:\t" + Convert.ToDecimal(((BaseEdit)finalizarVale.txtTransferencia).EditValue).ToString("c") + "\n";
				ValeImprimir = ValeImprimir + "Vuelto:\t" + Convert.ToDecimal(((BaseEdit)finalizarVale.txtCambio).EditValue).ToString("c") + "\n\n";
				if (finalizarVale.checkEditCuentaCasa.Checked)
				{
					ValeImprimir += "CUENTA CASA\n\n";
				}
				else
				{
					ValeImprimir = ValeImprimir + ValePieFirma + "\n\n";
				}
				UltimoVale = ValeImprimir;
				if (Imprimir)
				{
					try
					{
						PrintDocument printDocument = new PrintDocument();
						Font font = new Font("Times New Roman", 11f);
						RectangleF layoutArea = default;
						ref RectangleF reference = ref layoutArea;
						reference = new RectangleF(0f, 0f, printDocument.DefaultPageSettings.PrintableArea.Width - 1f, printDocument.DefaultPageSettings.PrintableArea.Height - 1f);
						SizeF layoutSize = layoutArea.Size;
						layoutSize.Height -= font.GetHeight();
						SolidBrush brush = new SolidBrush(Color.Black);
						string remainingText = ValeImprimir;
						printDocument.PrintPage += (object obj, PrintPageEventArgs e2) =>
						{
							SizeF sizeF = e2.Graphics.MeasureString(remainingText, font, layoutSize, StringFormat.GenericDefault, out var charactersFitted, out var _);
							string s = remainingText.Substring(0, charactersFitted);
							remainingText = remainingText.Substring(charactersFitted).Trim();
							e2.Graphics.DrawString(s, font, brush, layoutArea);
							e2.HasMorePages = remainingText.Length > 0;
						};
						printDocument.Print();
					}
					catch (Exception ex)
					{
						MessageBox.Show(ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
					}
				}
				txtEstado.Text = "Nueva Venta";
				dataGridView1.Rows.Clear();
				CalcularTotal();
			}
			txtEstado.Text = "Nueva Venta";
			dataGridView1.CurrentCell = dataGridView1.Rows[dataGridView1.Rows.Count - 1].Cells[1];
		}
		if (!(txtEstado.Text == "Devolución"))
		{
			return;
		}
		txtEstado.Text = "Cerrando Devolución";
		text = "";
		DevolucionFin devolucionFin = new DevolucionFin(TotalAPagar);
		if (devolucionFin.ShowDialog() == DialogResult.OK)
		{
			Ado1.SelecionSQL = "SELECT * FROM POS_Devolucion WHERE IdVenta=0";
			Ado1.Inicializar();
			Ado1.Nuevo();
			Ado1.Registro("IdVenta", IdVenta);
			Ado1.Registro("Fecha", DateTime.Now.ToString());
			Ado1.Registro("TotalEfectivo", ((BaseEdit)devolucionFin.txtEfectivo).EditValue.ToString());
			Ado1.Registro("TotalTransferencia", ((BaseEdit)devolucionFin.txtTransferencia).EditValue.ToString());
			Ado1.Salvar();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				if (Convert.ToDecimal(dataGridView1.Rows[i].Cells["Codigo"].Value) > 0m)
				{
					Ado1.SelecionSQL = "SELECT * FROM POS_Detalle WHERE IdVenta=" + IdVenta + " AND Codigo='" + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + "'";
					Ado1.Inicializar();
					decimal num = Convert.ToDecimal(Ado1.Registro("Cantidad")) - Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
					Ado1.SelecionSQL = "UPDATE POS_Detalle SET POS_Detalle.Cantidad = " + num + " WHERE (((POS_Detalle.IdVenta)=" + IdVenta + ") AND ((POS_Detalle.Codigo)='" + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + "'));";
					Ado1.Inicializar();
				}
			}
			StreamWriter streamWriter = new StreamWriter(Application.StartupPath + "\\CintaAuditora\\" + DateTime.Today.ToShortDateString().Replace("/", "-") + ".txt", append: true, Encoding.Default);
			streamWriter.WriteLine("- DEVOLUCIÓN -");
			streamWriter.WriteLine(DateTime.Now.ToString());
			streamWriter.WriteLine("del Vale # " + IdVenta);
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				if (Convert.ToDecimal(dataGridView1.Rows[i].Cells["Codigo"].Value) > 0m)
				{
					streamWriter.WriteLine("#" + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
					streamWriter.WriteLine(dataGridView1.Rows[i].Cells["Descripcion"].Value.ToString().Substring(0, Math.Min(20, dataGridView1.Rows[i].Cells["Descripcion"].Value.ToString().Length)));
					streamWriter.WriteLine("Precio: " + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Precio"].Value).ToString("c"));
					streamWriter.WriteLine("Devuelto: " + dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
					streamWriter.WriteLine("Importe: " + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value).ToString("c"));
					streamWriter.WriteLine("-------------------------");
				}
			}
			streamWriter.WriteLine("IMPORTE DEVUELTO TOTAL: " + txtImporteTotal.Text);
			streamWriter.WriteLine("Devuelto en Efectivo: " + Convert.ToDecimal(((BaseEdit)devolucionFin.txtEfectivo).EditValue).ToString("c"));
			streamWriter.WriteLine("Devuelto en Transfer: " + Convert.ToDecimal(((BaseEdit)devolucionFin.txtTransferencia).EditValue).ToString("c"));
			streamWriter.WriteLine("- FIN DEVOLUCIÓN -");
			streamWriter.WriteLine("");
			streamWriter.Close();
			text = ValeEncabezado;
			text = text + DateTime.Now.ToString() + "\n";
			text = text + "Devolución del Vale # " + IdVenta + "\n\n";
			text = text + "DEVUELTO: " + txtImporteTotal.Text + "\n";
			text = text + "Devuelto en Efectivo: " + Convert.ToDecimal(((BaseEdit)devolucionFin.txtEfectivo).EditValue).ToString("c") + "\n";
			text = text + "Devuelto en Transfer: " + Convert.ToDecimal(((BaseEdit)devolucionFin.txtTransferencia).EditValue).ToString("c") + "\n\n";
			text += ValePieFirma;
			ValeImprimir = text + ".";
			if (Imprimir)
			{
				try
				{
					PrintDocument printDocument = new PrintDocument();
					Font font2 = new Font("Times New Roman", 11f);
					RectangleF layoutArea2 = default;
					ref RectangleF reference2 = ref layoutArea2;
					reference2 = new RectangleF(0f, 0f, printDocument.DefaultPageSettings.PrintableArea.Width - 1f, printDocument.DefaultPageSettings.PrintableArea.Height - 1f);
					SizeF layoutSize2 = layoutArea2.Size;
					layoutSize2.Height -= font2.GetHeight();
					SolidBrush brush2 = new SolidBrush(Color.Black);
					string remainingText2 = ValeImprimir;
					printDocument.PrintPage += (object obj, PrintPageEventArgs e2) =>
					{
						SizeF sizeF = e2.Graphics.MeasureString(remainingText2, font2, layoutSize2, StringFormat.GenericDefault, out var charactersFitted, out var _);
						string s = remainingText2.Substring(0, charactersFitted);
						remainingText2 = remainingText2.Substring(charactersFitted).Trim();
						e2.Graphics.DrawString(s, font2, brush2, layoutArea2);
						e2.HasMorePages = remainingText2.Length > 0;
					};
					printDocument.Print();
				}
				catch (Exception ex)
				{
					MessageBox.Show(ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
				}
			}
			dataGridView1.Columns["Codigo"].ReadOnly = false;
			txtEstado.Text = "Nueva Venta";
			dataGridView1.Rows.Clear();
			CalcularTotal();
		}
		else
		{
			txtEstado.Text = "Devolución";
		}
	}

	private void Form1_KeyDown(object sender, KeyEventArgs e)
	{
		if (txtEstado.Text == "Nueva Venta" && e.KeyCode == Keys.F1)
		{
			if (dataGridView1.Rows.Count > 1)
			{
				if (MessageBox.Show("Desea guardar la Cuenta actual en memoria", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Exclamation, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
				{
					miVentaSalvada.Clear();
					for (int i = 0; i < dataGridView1.Rows.Count - 1; i++)
					{
						miVentaSalvada.Add(new VentaSalva(dataGridView1.Rows[i].Cells["Codigo"].Value.ToString(), dataGridView1.Rows[i].Cells["Descripcion"].Value.ToString(), Convert.ToDecimal(dataGridView1.Rows[i].Cells["Precio"].Value), Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value)));
					}
					dataGridView1.Rows.Clear();
					CalcularTotal();
					dataGridView1.CurrentCell = dataGridView1.Rows[0].Cells["Codigo"];
					labelF1.Font = new Font("Microsoft Sans Serif", 8.25f, FontStyle.Bold);
				}
			}
			else if (miVentaSalvada.Count > 0 && MessageBox.Show("Desea restaurar la Cuenta salvada en memoria", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
			{
				for (int i = 0; i < miVentaSalvada.Count; i++)
				{
					dataGridView1.Rows.Add(miVentaSalvada[i].Codigo, miVentaSalvada[i].Producto, miVentaSalvada[i].Precio, miVentaSalvada[i].Precio / TC, miVentaSalvada[i].Cantidad, 0, 0);
				}
				miVentaSalvada.Clear();
				labelF1.Font = new Font("Microsoft Sans Serif", 8.25f, FontStyle.Regular);
				CalcularTotal();
			}
		}
		else if (txtEstado.Text == "Devolución" && e.KeyCode == Keys.Escape)
		{
			if (MessageBox.Show("¿ Desea cancelar esta Devolución ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
			{
				dataGridView1.Rows.Clear();
				dataGridView1.Columns["Codigo"].ReadOnly = false;
				txtEstado.Text = "Nueva Venta";
				CalcularTotal();
				dataGridView1.Focus();
				dataGridView1.CurrentCell = dataGridView1.Rows[dataGridView1.Rows.Count - 1].Cells[1];
			}
		}
		else if (dataGridView1.Rows.Count == 1 && e.KeyCode == Keys.F8)
		{
			txtEstado.Text = "Devolución";
			SeleccionarVale seleccionarVale = new SeleccionarVale();
			if (seleccionarVale.ShowDialog() == DialogResult.OK)
			{
				IdVenta = ((BaseEdit)seleccionarVale.txtVale).EditValue.ToString();
				dataGridView1.Columns["Codigo"].ReadOnly = true;
				Ado1.SelecionSQL = "SELECT * FROM ConsultaProductosPOS WHERE IdVenta=" + IdVenta;
				Ado1.Inicializar();
				for (int i = 0; i < Ado1.CantRegistro; i++)
				{
					dataGridView1.Rows.Add(Ado1.Tabla.Rows[i]["Codigo"].ToString(), Ado1.Tabla.Rows[i]["Nombre"].ToString(), Convert.ToDecimal(Ado1.Tabla.Rows[i]["PVenta"]), 0, 0, 0, 0, false);
				}
			}
			else
			{
				txtEstado.Text = "Nueva Venta";
			}
		}
		else
		{
			if (e.KeyCode == Keys.F9 && UltimoVale != "")
			{
				if (!Imprimir)
				{
					return;
				}
				try
				{
					PrintDocument printDocument = new PrintDocument();
					Font font = new Font("Times New Roman", 11f);
					RectangleF layoutArea = default;
					ref RectangleF reference = ref layoutArea;
					reference = new RectangleF(0f, 0f, printDocument.DefaultPageSettings.PrintableArea.Width - 1f, printDocument.DefaultPageSettings.PrintableArea.Height - 1f);
					SizeF layoutSize = layoutArea.Size;
					layoutSize.Height -= font.GetHeight();
					SolidBrush brush = new SolidBrush(Color.Black);
					string remainingText = UltimoVale;
					printDocument.PrintPage += (object obj, PrintPageEventArgs e2) =>
					{
						SizeF sizeF = e2.Graphics.MeasureString(remainingText, font, layoutSize, StringFormat.GenericDefault, out var charactersFitted, out var _);
						string s = remainingText.Substring(0, charactersFitted);
						remainingText = remainingText.Substring(charactersFitted).Trim();
						e2.Graphics.DrawString(s, font, brush, layoutArea);
						e2.HasMorePages = remainingText.Length > 0;
					};
					printDocument.Print();
					return;
				}
				catch (Exception ex)
				{
					MessageBox.Show(ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
					return;
				}
			}
			if (txtEstado.Text == "Nueva Venta" && e.KeyCode == Keys.F5)
			{
				BuscarFamilia buscarFamilia = new BuscarFamilia();
				if (buscarFamilia.ShowDialog() == DialogResult.OK)
				{
					for (int i = 0; i < buscarFamilia.misProductos.Count; i++)
					{
						Ado1.SelecionSQL = "SELECT Nombre, PVenta FROM CartasTecnicas WHERE Codigo='" + buscarFamilia.misProductos[i].Codigo + "'";
						Ado1.Inicializar();
						decimal num = Convert.ToDecimal(Ado1.Registro("PVenta"));
						dataGridView1.Rows.Add(buscarFamilia.misProductos[i].Codigo, Ado1.Registro("Nombre"), num, num / TC, buscarFamilia.misProductos[i].Cantidad, 0, 0);
					}
					CalcularTotal();
				}
			}
			else if (txtEstado.Text == "Nueva Venta" && dataGridView1.Rows.Count > 1 && e.KeyCode == Keys.Delete && dataGridView1.SelectedCells[0].RowIndex != dataGridView1.Rows.Count - 1)
			{
				if (dataGridView1.CurrentCell.ColumnIndex != 4)
				{
					dataGridView1.Rows.RemoveAt(dataGridView1.SelectedCells[0].RowIndex);
					CalcularTotal();
				}
			}
			else if (e.KeyCode == Keys.F12)
			{
				CuadreCaja cuadreCaja = new CuadreCaja();
				cuadreCaja.ShowDialog();
			}
			else
			{
				if (!(txtEstado.Text == "Nueva Venta") || dataGridView1.CurrentCell.ColumnIndex != 1 || e.KeyValue < 65 || e.KeyValue > 90)
				{
					return;
				}
				BuscarCodigo buscarCodigo = new BuscarCodigo(xCodigoP: false, e.KeyData.ToString());
				if (buscarCodigo.ShowDialog() == DialogResult.OK)
				{
					MostrarCantidad = false;
					int rowIndex = dataGridView1.CurrentCell.RowIndex;
					string text = ((BaseEdit)buscarCodigo.txtProducto).EditValue.ToString();
					Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas WHERE Codigo='" + text + "'";
					Ado1.Inicializar();
					int num2 = 0;
					if (dataGridView1.SelectedCells[0].RowIndex == dataGridView1.Rows.Count - 1)
					{
						dataGridView1.Rows.Add();
						num2 = 1;
					}
					dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex - num2].Cells["Codigo"].Value = text;
					dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex - num2].Cells["Descripcion"].Value = Ado1.Registro("Nombre");
					dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex - num2].Cells["Precio"].Value = Convert.ToDecimal(Ado1.Registro("PVenta"));
					dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex - num2].Cells["PrecioUSD"].Value = Convert.ToDecimal(dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex - num2].Cells["Precio"].Value) / TC;
					if (dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex - num2].Cells["Cantidad"].Value == null)
					{
						dataGridView1.Rows[dataGridView1.SelectedCells[0].RowIndex - num2].Cells["Cantidad"].Value = 1;
					}
					CalcularTotal();
					dataGridView1.CurrentCell = dataGridView1.Rows[rowIndex].Cells["Cantidad"];
				}
			}
		}
	}

	private void labelF1_Click(object sender, EventArgs e)
	{
		SendKeys.Send("{F1}");
	}

	private void labelF5_Click(object sender, EventArgs e)
	{
		SendKeys.Send("{F5}");
	}

	private void labelF8_Click(object sender, EventArgs e)
	{
		SendKeys.Send("{F8}");
	}

	private void labelF9_Click(object sender, EventArgs e)
	{
		SendKeys.Send("{F9}");
	}

	private void labelDEL_Click(object sender, EventArgs e)
	{
		SendKeys.Send("{DELETE}");
	}

	private void labelF12_Click(object sender, EventArgs e)
	{
		SendKeys.Send("{F12}");
	}

	private void bTasaCambio_Click(object sender, EventArgs e)
	{
		TasaCambio tasaCambio = new TasaCambio();
		if (tasaCambio.ShowDialog() == DialogResult.OK)
		{
			TC = tasaCambio.txtTasaCambio.Value;
			bTasaCambio.Text = "1 USD = " + TC.ToString("c") + " CUP";
			for (int i = 0; i < dataGridView1.Rows.Count - 1; i++)
			{
				dataGridView1.Rows[i].Cells["PrecioUSD"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["Precio"].Value) / TC;
			}
			CalcularTotal();
		}
	}

	private void dataGridView1_CellEndEdit(object sender, DataGridViewCellEventArgs e)
	{
		if (dataGridView1.Rows.Count <= 1 || dataGridView1.CurrentCell.ColumnIndex != 4 || !(txtEstado.Text == "Nueva Venta"))
		{
			return;
		}
		try
		{
			if (MostrarCantidad)
			{
				dataGridView1.CurrentCell = dataGridView1.Rows[0].Cells[0];
				return;
			}
			dataGridView1.CurrentCell = dataGridView1.Rows[0].Cells[1];
			MostrarCantidad = true;
		}
		catch
		{
		}
	}

	private void labelPrinter_Click(object sender, EventArgs e)
	{
		Imprimir = !Imprimir;
		if (Imprimir)
		{
			labelPrinter.Text = "Printer: SI";
		}
		else
		{
			labelPrinter.Text = "Printer: NO";
		}
		StreamWriter streamWriter = new StreamWriter(Application.StartupPath + "\\config.ini", append: false);
		streamWriter.WriteLine(Imprimir.ToString());
		streamWriter.Close();
	}

	protected override void Dispose(bool disposing)
	{
		if (disposing && components != null)
		{
			components.Dispose();
		}
		base.Dispose(disposing);
	}

	private void InitializeComponent()
	{
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle3 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle4 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle5 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle6 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.POS));
		this.panel1 = new System.Windows.Forms.Panel();
		this.txtHora = new System.Windows.Forms.Label();
		this.txtFecha = new System.Windows.Forms.Label();
		this.timer1 = new System.Windows.Forms.Timer(this.components);
		this.panel2 = new System.Windows.Forms.Panel();
		this.txtEstado = new System.Windows.Forms.Label();
		this.txtImporteTotal = new System.Windows.Forms.Label();
		this.dataGridView1 = new System.Windows.Forms.DataGridView();
		this.Codigo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Descripcion = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Precio = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.PrecioUSD = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Cantidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Importe = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.ImporteUSD = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.tableLayoutPanel1 = new System.Windows.Forms.TableLayoutPanel();
		this.labelF9 = new System.Windows.Forms.Label();
		this.labelF1 = new System.Windows.Forms.Label();
		this.bTasaCambio = new System.Windows.Forms.Button();
		this.labelF12 = new System.Windows.Forms.Label();
		this.labelF8 = new System.Windows.Forms.Label();
		this.labelF5 = new System.Windows.Forms.Label();
		this.labelDEL = new System.Windows.Forms.Label();
		this.panel3 = new System.Windows.Forms.Panel();
		this.txtImporteUSD = new System.Windows.Forms.Label();
		this.txtCantidad = new System.Windows.Forms.Label();
		this.txtImporte = new System.Windows.Forms.Label();
		this.labelPrinter = new System.Windows.Forms.Label();
		this.panel1.SuspendLayout();
		this.panel2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).BeginInit();
		this.tableLayoutPanel1.SuspendLayout();
		this.panel3.SuspendLayout();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.White;
		this.panel1.Controls.Add(this.txtHora);
		this.panel1.Controls.Add(this.txtFecha);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Top;
		this.panel1.Location = new System.Drawing.Point(0, 0);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(1129, 49);
		this.panel1.TabIndex = 0;
		this.txtHora.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.txtHora.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtHora.Location = new System.Drawing.Point(959, 13);
		this.txtHora.Name = "txtHora";
		this.txtHora.Size = new System.Drawing.Size(158, 23);
		this.txtHora.TabIndex = 1;
		this.txtHora.Text = "10:12:00 a.m.";
		this.txtHora.TextAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.txtFecha.AutoSize = true;
		this.txtFecha.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtFecha.Location = new System.Drawing.Point(15, 12);
		this.txtFecha.Name = "txtFecha";
		this.txtFecha.Size = new System.Drawing.Size(365, 24);
		this.txtFecha.TabIndex = 0;
		this.txtFecha.Text = "Hoy es Miercoles, 1 de Abril del  2018";
		this.txtFecha.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.timer1.Enabled = true;
		this.timer1.Interval = 1000;
		this.timer1.Tick += new System.EventHandler(this.timer1_Tick);
		this.panel2.BackColor = System.Drawing.Color.Black;
		this.panel2.Controls.Add(this.txtEstado);
		this.panel2.Controls.Add(this.txtImporteTotal);
		this.panel2.Dock = System.Windows.Forms.DockStyle.Top;
		this.panel2.Location = new System.Drawing.Point(0, 49);
		this.panel2.Name = "panel2";
		this.panel2.Size = new System.Drawing.Size(1129, 79);
		this.panel2.TabIndex = 1;
		this.txtEstado.AutoSize = true;
		this.txtEstado.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtEstado.ForeColor = System.Drawing.Color.White;
		this.txtEstado.Location = new System.Drawing.Point(7, 52);
		this.txtEstado.Name = "txtEstado";
		this.txtEstado.Size = new System.Drawing.Size(112, 20);
		this.txtEstado.TabIndex = 0;
		this.txtEstado.Text = "Nueva Venta";
		this.txtImporteTotal.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.txtImporteTotal.Font = new System.Drawing.Font("Microsoft Sans Serif", 30f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtImporteTotal.ForeColor = System.Drawing.Color.White;
		this.txtImporteTotal.Location = new System.Drawing.Point(451, 13);
		this.txtImporteTotal.Name = "txtImporteTotal";
		this.txtImporteTotal.Size = new System.Drawing.Size(666, 53);
		this.txtImporteTotal.TabIndex = 1;
		this.txtImporteTotal.Text = "$0.00";
		this.txtImporteTotal.TextAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.dataGridView1.AllowUserToResizeColumns = false;
		this.dataGridView1.AllowUserToResizeRows = false;
		this.dataGridView1.AutoSizeRowsMode = System.Windows.Forms.DataGridViewAutoSizeRowsMode.AllCells;
		dataGridViewCellStyle.Alignment = System.Windows.Forms.DataGridViewContentAlignment.MiddleLeft;
		dataGridViewCellStyle.BackColor = System.Drawing.SystemColors.Control;
		dataGridViewCellStyle.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		dataGridViewCellStyle.ForeColor = System.Drawing.SystemColors.WindowText;
		dataGridViewCellStyle.SelectionBackColor = System.Drawing.SystemColors.Highlight;
		dataGridViewCellStyle.SelectionForeColor = System.Drawing.SystemColors.HighlightText;
		dataGridViewCellStyle.WrapMode = System.Windows.Forms.DataGridViewTriState.True;
		this.dataGridView1.ColumnHeadersDefaultCellStyle = dataGridViewCellStyle;
		this.dataGridView1.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
		this.dataGridView1.Columns.AddRange(this.Codigo, this.Descripcion, this.Precio, this.PrecioUSD, this.Cantidad, this.Importe, this.ImporteUSD);
		dataGridViewCellStyle2.Alignment = System.Windows.Forms.DataGridViewContentAlignment.MiddleLeft;
		dataGridViewCellStyle2.BackColor = System.Drawing.SystemColors.Window;
		dataGridViewCellStyle2.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		dataGridViewCellStyle2.ForeColor = System.Drawing.SystemColors.ControlText;
		dataGridViewCellStyle2.SelectionBackColor = System.Drawing.SystemColors.Highlight;
		dataGridViewCellStyle2.SelectionForeColor = System.Drawing.SystemColors.HighlightText;
		dataGridViewCellStyle2.WrapMode = System.Windows.Forms.DataGridViewTriState.False;
		this.dataGridView1.DefaultCellStyle = dataGridViewCellStyle2;
		this.dataGridView1.Dock = System.Windows.Forms.DockStyle.Fill;
		this.dataGridView1.Location = new System.Drawing.Point(0, 128);
		this.dataGridView1.MultiSelect = false;
		this.dataGridView1.Name = "dataGridView1";
		this.dataGridView1.RowHeadersWidth = 30;
		this.dataGridView1.Size = new System.Drawing.Size(1129, 520);
		this.dataGridView1.TabIndex = 2;
		this.dataGridView1.CellEndEdit += new System.Windows.Forms.DataGridViewCellEventHandler(this.dataGridView1_CellEndEdit);
		this.dataGridView1.CellValueChanged += new System.Windows.Forms.DataGridViewCellEventHandler(this.dataGridView1_CellValueChanged);
		this.dataGridView1.KeyDown += new System.Windows.Forms.KeyEventHandler(this.dataGridView1_KeyDown);
		this.Codigo.HeaderText = "Código";
		this.Codigo.Name = "Codigo";
		this.Codigo.Resizable = System.Windows.Forms.DataGridViewTriState.False;
		this.Codigo.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
		this.Codigo.Width = 150;
		this.Descripcion.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.Fill;
		this.Descripcion.HeaderText = "Descripción";
		this.Descripcion.Name = "Descripcion";
		this.Descripcion.ReadOnly = true;
		this.Descripcion.Resizable = System.Windows.Forms.DataGridViewTriState.True;
		this.Precio.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle3.Format = "c";
		this.Precio.DefaultCellStyle = dataGridViewCellStyle3;
		this.Precio.HeaderText = "Precio CUP";
		this.Precio.Name = "Precio";
		this.Precio.ReadOnly = true;
		this.Precio.Width = 115;
		this.PrecioUSD.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle4.Format = "c";
		this.PrecioUSD.DefaultCellStyle = dataGridViewCellStyle4;
		this.PrecioUSD.HeaderText = "Precio USD";
		this.PrecioUSD.Name = "PrecioUSD";
		this.PrecioUSD.ReadOnly = true;
		this.PrecioUSD.Width = 107;
		this.Cantidad.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Cantidad.HeaderText = "Cantidad";
		this.Cantidad.Name = "Cantidad";
		this.Cantidad.Width = 98;
		this.Importe.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle5.Format = "c";
		this.Importe.DefaultCellStyle = dataGridViewCellStyle5;
		this.Importe.HeaderText = "Importe CUP";
		this.Importe.Name = "Importe";
		this.Importe.ReadOnly = true;
		this.Importe.Width = 115;
		this.ImporteUSD.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle6.Format = "c";
		this.ImporteUSD.DefaultCellStyle = dataGridViewCellStyle6;
		this.ImporteUSD.HeaderText = "Importe USD";
		this.ImporteUSD.Name = "ImporteUSD";
		this.ImporteUSD.ReadOnly = true;
		this.ImporteUSD.Width = 117;
		this.tableLayoutPanel1.CellBorderStyle = System.Windows.Forms.TableLayoutPanelCellBorderStyle.Single;
		this.tableLayoutPanel1.ColumnCount = 8;
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 12.5f));
		this.tableLayoutPanel1.Controls.Add(this.labelPrinter, 0, 0);
		this.tableLayoutPanel1.Controls.Add(this.labelF9, 5, 0);
		this.tableLayoutPanel1.Controls.Add(this.labelF1, 2, 0);
		this.tableLayoutPanel1.Controls.Add(this.bTasaCambio, 6, 0);
		this.tableLayoutPanel1.Controls.Add(this.labelF12, 7, 0);
		this.tableLayoutPanel1.Controls.Add(this.labelF8, 4, 0);
		this.tableLayoutPanel1.Controls.Add(this.labelF5, 3, 0);
		this.tableLayoutPanel1.Controls.Add(this.labelDEL, 1, 0);
		this.tableLayoutPanel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.tableLayoutPanel1.Location = new System.Drawing.Point(0, 690);
		this.tableLayoutPanel1.Name = "tableLayoutPanel1";
		this.tableLayoutPanel1.RowCount = 1;
		this.tableLayoutPanel1.RowStyles.Add(new System.Windows.Forms.RowStyle(System.Windows.Forms.SizeType.Percent, 100f));
		this.tableLayoutPanel1.Size = new System.Drawing.Size(1129, 39);
		this.tableLayoutPanel1.TabIndex = 4;
		this.labelF9.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.labelF9.AutoSize = true;
		this.labelF9.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.labelF9.Location = new System.Drawing.Point(709, 1);
		this.labelF9.Name = "labelF9";
		this.labelF9.Size = new System.Drawing.Size(134, 37);
		this.labelF9.TabIndex = 12;
		this.labelF9.Text = "F9 - Imprimir Último Vale";
		this.labelF9.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelF9.Click += new System.EventHandler(this.labelF9_Click);
		this.labelF1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.labelF1.AutoSize = true;
		this.labelF1.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.labelF1.Location = new System.Drawing.Point(286, 1);
		this.labelF1.Name = "labelF1";
		this.labelF1.Size = new System.Drawing.Size(134, 37);
		this.labelF1.TabIndex = 11;
		this.labelF1.Text = "F1 - Memoria";
		this.labelF1.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelF1.Click += new System.EventHandler(this.labelF1_Click);
		this.bTasaCambio.Dock = System.Windows.Forms.DockStyle.Fill;
		this.bTasaCambio.FlatAppearance.BorderSize = 0;
		this.bTasaCambio.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
		this.bTasaCambio.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.bTasaCambio.Location = new System.Drawing.Point(850, 4);
		this.bTasaCambio.Name = "bTasaCambio";
		this.bTasaCambio.Size = new System.Drawing.Size(134, 31);
		this.bTasaCambio.TabIndex = 9;
		this.bTasaCambio.TabStop = false;
		this.bTasaCambio.Text = "TC: 1 USD = 350 CUP";
		this.bTasaCambio.UseVisualStyleBackColor = true;
		this.bTasaCambio.Click += new System.EventHandler(this.bTasaCambio_Click);
		this.labelF12.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.labelF12.AutoSize = true;
		this.labelF12.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.labelF12.Location = new System.Drawing.Point(991, 1);
		this.labelF12.Name = "labelF12";
		this.labelF12.Size = new System.Drawing.Size(134, 37);
		this.labelF12.TabIndex = 4;
		this.labelF12.Text = "F12 - Cuadre de Caja";
		this.labelF12.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelF12.Click += new System.EventHandler(this.labelF12_Click);
		this.labelF8.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.labelF8.AutoSize = true;
		this.labelF8.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.labelF8.Location = new System.Drawing.Point(568, 1);
		this.labelF8.Name = "labelF8";
		this.labelF8.Size = new System.Drawing.Size(134, 37);
		this.labelF8.TabIndex = 10;
		this.labelF8.Text = "F8 - Devolución";
		this.labelF8.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelF8.Click += new System.EventHandler(this.labelF8_Click);
		this.labelF5.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.labelF5.AutoSize = true;
		this.labelF5.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.labelF5.Location = new System.Drawing.Point(427, 1);
		this.labelF5.Name = "labelF5";
		this.labelF5.Size = new System.Drawing.Size(134, 37);
		this.labelF5.TabIndex = 3;
		this.labelF5.Text = "F5 - Buscar x Familia";
		this.labelF5.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelF5.Click += new System.EventHandler(this.labelF5_Click);
		this.labelDEL.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.labelDEL.AutoSize = true;
		this.labelDEL.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.labelDEL.Location = new System.Drawing.Point(145, 1);
		this.labelDEL.Name = "labelDEL";
		this.labelDEL.Size = new System.Drawing.Size(134, 37);
		this.labelDEL.TabIndex = 6;
		this.labelDEL.Text = "Del - Eliminar un código";
		this.labelDEL.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelDEL.Click += new System.EventHandler(this.labelDEL_Click);
		this.panel3.Controls.Add(this.txtImporteUSD);
		this.panel3.Controls.Add(this.txtCantidad);
		this.panel3.Controls.Add(this.txtImporte);
		this.panel3.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel3.Location = new System.Drawing.Point(0, 648);
		this.panel3.Name = "panel3";
		this.panel3.Size = new System.Drawing.Size(1129, 42);
		this.panel3.TabIndex = 5;
		this.txtImporteUSD.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.txtImporteUSD.BackColor = System.Drawing.Color.White;
		this.txtImporteUSD.BorderStyle = System.Windows.Forms.BorderStyle.Fixed3D;
		this.txtImporteUSD.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtImporteUSD.Location = new System.Drawing.Point(962, 6);
		this.txtImporteUSD.Name = "txtImporteUSD";
		this.txtImporteUSD.Size = new System.Drawing.Size(160, 30);
		this.txtImporteUSD.TabIndex = 3;
		this.txtImporteUSD.Text = "$ 0.00";
		this.txtImporteUSD.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.txtCantidad.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.txtCantidad.BackColor = System.Drawing.Color.White;
		this.txtCantidad.BorderStyle = System.Windows.Forms.BorderStyle.Fixed3D;
		this.txtCantidad.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtCantidad.Location = new System.Drawing.Point(690, 6);
		this.txtCantidad.Name = "txtCantidad";
		this.txtCantidad.Size = new System.Drawing.Size(100, 30);
		this.txtCantidad.TabIndex = 2;
		this.txtCantidad.Text = "0";
		this.txtCantidad.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.txtImporte.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.txtImporte.BackColor = System.Drawing.Color.White;
		this.txtImporte.BorderStyle = System.Windows.Forms.BorderStyle.Fixed3D;
		this.txtImporte.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtImporte.Location = new System.Drawing.Point(796, 6);
		this.txtImporte.Name = "txtImporte";
		this.txtImporte.Size = new System.Drawing.Size(160, 30);
		this.txtImporte.TabIndex = 0;
		this.txtImporte.Text = "$ 0.00";
		this.txtImporte.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelPrinter.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.labelPrinter.AutoSize = true;
		this.labelPrinter.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.labelPrinter.Location = new System.Drawing.Point(4, 1);
		this.labelPrinter.Name = "labelPrinter";
		this.labelPrinter.Size = new System.Drawing.Size(134, 37);
		this.labelPrinter.TabIndex = 13;
		this.labelPrinter.Text = "Printer: SI";
		this.labelPrinter.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.labelPrinter.Click += new System.EventHandler(this.labelPrinter_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(1129, 729);
		base.Controls.Add(this.dataGridView1);
		base.Controls.Add(this.panel3);
		base.Controls.Add(this.tableLayoutPanel1);
		base.Controls.Add(this.panel2);
		base.Controls.Add(this.panel1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.KeyPreview = true;
		base.MinimizeBox = false;
		base.Name = "POS";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterScreen;
		this.Text = "P.O.S - Sistema para Puntos de Venta";
		base.WindowState = System.Windows.Forms.FormWindowState.Maximized;
		base.Load += new System.EventHandler(this.Form1_Load);
		base.KeyDown += new System.Windows.Forms.KeyEventHandler(this.Form1_KeyDown);
		this.panel1.ResumeLayout(false);
		this.panel1.PerformLayout();
		this.panel2.ResumeLayout(false);
		this.panel2.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).EndInit();
		this.tableLayoutPanel1.ResumeLayout(false);
		this.tableLayoutPanel1.PerformLayout();
		this.panel3.ResumeLayout(false);
		base.ResumeLayout(false);
	}
}
