using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;
using DevExpress.XtraPrinting;
using OptimaVentas.Properties;
using Word;

namespace OptimaVentas;

public class Ventas_Nueva : Form
{
	private int IdVenta;

	private AdoFacil Ado1 = new AdoFacil();

	private AdoFacil AdoProd = new AdoFacil();

	private bool Editar = true;

	private IContainer components = null;

	private DateEdit txtFecha;

	private Label label1;

	private Label txtNo;

	private Panel panel1;

	private Button bAceptar;

	private Label label2;

	private TextEdit txtImporteTotal;

	private Button bHalarVenta;

	private Button bImprimir;

	private LookUpEdit txtDpto;

	private Label label3;

	private CheckEdit checkEditInventariada;

	private TabControl tabControl1;

	private TabPage tabPage1;

	private TabPage tabPage2;

	private MemoEdit txtObservaciones;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem agregarProductoToolStripMenuItem;

	private Label label6;

	private TextEdit txtTotalTransferencia;

	private Label label5;

	private TextEdit txtTotalEfectivo;

	private CheckEdit checkEditConsignacion;

	private ComboBoxEdit txtCliente;

	private Label labelCliente;

	private ComboBoxEdit txtEntragado;

	private Label labelEntragado;

	private DXErrorProvider dxErrorProvider1;

	private Label label4;

	private TextEdit txtSalarioTotal;

	private Button bArqueo;

	private OpenFileDialog openFileDialog1;

	private Label label7;

	private TextEdit txtCajero;

	private TabPage tabPage3;

	private Label label8;

	private TextEdit txtExtracciones;

	private ContextMenuStrip contextMenuStrip2;

	private ToolStripMenuItem exportarPDFToolStripMenuItem;

	private ToolStripMenuItem imprimirToolStripMenuItem;

	private DataGridView dataGridView1;

	private DataGridViewTextBoxColumn IdCartaTecnica;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Nombre;

	private DataGridViewTextBoxColumn PVenta;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	private DataGridViewTextBoxColumn Salario;

	private DataGridViewTextBoxColumn SalarioUnidad;

	private DataGridViewTextBoxColumn SalarioPorciento;

	private ToolStripMenuItem nuevaToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem1;

	private ToolStripMenuItem modificarToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem3;

	private ToolStripMenuItem eliminarToolStripMenuItem;

	private DataGridView dataGridView2;

	private DataGridViewTextBoxColumn Id;

	private DataGridViewTextBoxColumn Tipo;

	private DataGridViewTextBoxColumn Monto;

	private DataGridViewTextBoxColumn Nota;

	private Label label9;

	private TextEdit txtTOTAL;

	public Ventas_Nueva(int IdVentaP)
	{
		InitializeComponent();
		IdVenta = IdVentaP;
	}

	private void Ventas_Nueva_Load(object sender, EventArgs e)
	{
		AdoProd.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY IdDpto";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		if (IdVenta == 0)
		{
			txtFecha.DateTime = DateTime.Today;
			((BaseEdit)txtDpto).EditValue = 1;
			return;
		}
		bHalarVenta.Enabled = false;
		Ado1.SelecionSQL = "SELECT * FROM Ventas WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar();
		txtNo.Text = "No. " + Ado1.Registro("IdVenta");
		txtFecha.DateTime = Convert.ToDateTime(Ado1.Registro("Fecha"));
		((BaseEdit)txtDpto).EditValue = Convert.ToInt32(Ado1.Registro("Departamento"));
		checkEditInventariada.Checked = Convert.ToBoolean(Ado1.Registro("Inventariada"));
		((Control)(object)txtObservaciones).Text = Ado1.Registro("Observaciones");
		((BaseEdit)txtTotalEfectivo).EditValue = Convert.ToDecimal(Ado1.Registro("TotalEfectivo"));
		((BaseEdit)txtTotalTransferencia).EditValue = Convert.ToDecimal(Ado1.Registro("TotalTransferencia"));
		((Control)(object)txtCajero).Text = Ado1.Registro("Cajero");
		AdoProd.SelecionSQL = "SELECT Ventas_Detalle.IdCartaTecnica, ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre, Ventas_Detalle.PVenta, Ventas_Detalle.Cantidad, ConsultaCartaTecnica.PCosto, Ventas_Detalle.Salario, ConsultaCartaTecnica.SalarioUnidad, ConsultaCartaTecnica.SalarioPorciento\r\n                                        FROM ConsultaCartaTecnica INNER JOIN Ventas_Detalle ON ConsultaCartaTecnica.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica\r\n                                        WHERE (((Ventas_Detalle.IdVenta)=" + IdVenta + ")) ORDER BY ConsultaCartaTecnica.IdCartaTecnica;";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["IdCartaTecnica"].ToString(), AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"].ToString(), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PVenta"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Cantidad"]), 0, Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Salario"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["SalarioUnidad"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["SalarioPorciento"]));
		}
		CalcularTotales();
		AdoProd.SelecionSQL = "SELECT Tipo, Cantidad, Observaciones FROM Ventas_Extracciones WHERE IdVenta=" + IdVenta;
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView2.Rows.Add(i + 1, AdoProd.Tabla.Rows[i]["Tipo"].ToString(), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Cantidad"]), AdoProd.Tabla.Rows[i]["Observaciones"].ToString());
		}
		CalcularExtracciones();
		if (checkEditInventariada.Checked)
		{
			Text = "Ventas - Ver";
			Editar = false;
			((RepositoryItem)txtFecha.Properties).ReadOnly = true;
			((RepositoryItem)txtDpto.Properties).ReadOnly = true;
			((RepositoryItem)checkEditInventariada.Properties).ReadOnly = true;
			((RepositoryItem)checkEditConsignacion.Properties).ReadOnly = true;
			bAceptar.Enabled = false;
			dataGridView1.ReadOnly = true;
			dataGridView1.AllowUserToDeleteRows = false;
			dataGridView1.ContextMenuStrip = null;
			((RepositoryItem)txtObservaciones.Properties).ReadOnly = true;
			dataGridView2.ReadOnly = true;
			dataGridView2.ContextMenuStrip = null;
			((RepositoryItem)txtCliente.Properties).ReadOnly = true;
			((RepositoryItem)txtEntragado.Properties).ReadOnly = true;
			bArqueo.Enabled = false;
		}
		else
		{
			Text = "Ventas - Modificar";
		}
	}

	private void txtDpto_EditValueChanged(object sender, EventArgs e)
	{
		if (((BaseEdit)txtDpto).EditValue != null && Editar)
		{
			dataGridView1.Rows.Clear();
			if (IdVenta == 0)
			{
				bHalarVenta.Enabled = true;
			}
		}
	}

	private void bHalarVenta_Click(object sender, EventArgs e)
	{
		SeleccionarCajas seleccionarCajas = new SeleccionarCajas(Convert.ToInt32(((BaseEdit)txtDpto).EditValue));
		if (seleccionarCajas.ShowDialog() != DialogResult.OK)
		{
			return;
		}
		dataGridView1.Rows.Clear();
		AdoProd.SelecionSQL = "DELETE FROM TEMP";
		AdoProd.Inicializar_NoKey();
		for (int i = 0; i < ((BaseListBoxControl)seleccionarCajas.checkCajas).ItemCount; i++)
		{
			if (((BaseCheckedListBoxControl)seleccionarCajas.checkCajas).GetItemCheckState(i) != CheckState.Checked)
			{
				continue;
			}
			AdoProd.SelecionSQL = "SELECT * FROM RedCajas WHERE IdCaja=" + ((BaseListBoxControl)seleccionarCajas.checkCajas).GetItemValue(i);
			AdoProd.Inicializar();
			string text = AdoProd.Registro("No");
			string text2 = AdoProd.Registro("IP");
			string text3 = AdoProd.Registro("Tipo");
			if (text3 == "Optima")
			{
				AdoProd.SelecionSQL = "SELECT * FROM HalaVenta ORDER BY Id";
				AdoProd.Inicializar();
				StreamWriter streamWriter = new StreamWriter(Application.StartupPath + "\\in.cmd", append: false, Encoding.Default);
				for (int j = 0; j < 16; j++)
				{
					switch (j)
					{
					case 5:
						streamWriter.WriteLine(AdoProd.Tabla.Rows[j]["text"].ToString() + text2);
						break;
					case 7:
					case 12:
						streamWriter.WriteLine(AdoProd.Tabla.Rows[j]["text"].ToString() + text);
						break;
					case 8:
						streamWriter.WriteLine(AdoProd.Tabla.Rows[j]["text"].ToString() + Application.StartupPath + "\\in.txt");
						break;
					case 13:
						streamWriter.WriteLine(AdoProd.Tabla.Rows[j]["text"].ToString() + Application.StartupPath + "\\inT.txt");
						break;
					default:
						streamWriter.WriteLine(AdoProd.Tabla.Rows[j]["text"].ToString());
						break;
					}
				}
				streamWriter.Close();
				Process.Start("qdriver.exe", "in.cmd");
				int num = 1;
				while (num > 0)
				{
					Process[] processesByName = Process.GetProcessesByName("qdriver");
					num = processesByName.Length;
				}
				if (File.Exists(Application.StartupPath + "\\in.txt"))
				{
					StreamReader streamReader = new StreamReader(Application.StartupPath + "\\in.txt", Encoding.Default);
					streamReader.ReadLine();
					AdoProd.SelecionSQL = "SELECT * FROM TEMP";
					AdoProd.Inicializar_NoKey();
					while (!streamReader.EndOfStream)
					{
						string text4 = streamReader.ReadLine();
						if (text4.Substring(0, 7) == "0;0;0;0")
						{
							break;
						}
						string text5 = "0000000000000" + text4.Substring(8, text4.IndexOf(";", 8) - 8);
						int num2 = text4.IndexOf(";", text4.IndexOf("\"")) + 2;
						decimal num3 = Convert.ToDecimal(text4.Substring(num2, text4.IndexOf(";", num2) - num2));
						AdoProd.Nuevo();
						AdoProd.Registro("Codigo", text5.Substring(text5.Length - 6, 6));
						AdoProd.Registro("Cant", num3.ToString());
						AdoProd.SalvarMemoria();
					}
					streamReader.Close();
					AdoProd.ActualizarCambios();
				}
				if (File.Exists(Application.StartupPath + "\\inT.txt"))
				{
					StreamReader streamReader = new StreamReader(Application.StartupPath + "\\inT.txt", Encoding.Default);
					streamReader.ReadLine();
					string text6 = streamReader.ReadLine();
					if (text6.ToLower().IndexOf("efectivo") > 0)
					{
						text6 = text6.Substring(text6.ToLower().IndexOf("efectivo") + 10);
						char[] separator = new char[1] { ';' };
						string[] array = text6.Split(separator, StringSplitOptions.RemoveEmptyEntries);
						decimal num4 = Convert.ToDecimal(array[1].Replace(",", ""));
						((BaseEdit)txtTotalEfectivo).EditValue = num4;
					}
					else
					{
						((BaseEdit)txtTotalEfectivo).EditValue = 0;
					}
					streamReader.Close();
				}
				File.Delete(Application.StartupPath + "\\in.cmd");
				File.Delete(Application.StartupPath + "\\in.txt");
				File.Delete(Application.StartupPath + "\\inT.txt");
				continue;
			}
			AdoFacil adoFacil = new AdoFacil();
			adoFacil.MDBLocalizacion = text2 + "\\pos.cab";
			AdoProd.SelecionSQL = "SELECT * FROM TEMP";
			AdoProd.Inicializar_NoKey();
			adoFacil.SelecionSQL = "SELECT POS_Detalle.Codigo, Sum(POS_Detalle.Cantidad) AS Cantidad, POS_Detalle.PVenta\r\n                                                    FROM POS_Detalle\r\n                                                    GROUP BY POS_Detalle.Codigo, POS_Detalle.PVenta\r\n                                                    HAVING (((Sum(POS_Detalle.Cantidad))>0));";
			adoFacil.Inicializar();
			if (adoFacil.CantRegistro > 0)
			{
				for (int j = 0; j < adoFacil.CantRegistro; j++)
				{
					AdoProd.Nuevo();
					AdoProd.Registro("Codigo", adoFacil.Tabla.Rows[j]["Codigo"].ToString());
					AdoProd.Registro("Cant", adoFacil.Tabla.Rows[j]["Cantidad"].ToString());
					AdoProd.Registro("PVenta", adoFacil.Tabla.Rows[j]["PVenta"].ToString());
					AdoProd.SalvarMemoria();
				}
				AdoProd.ActualizarCambios();
				adoFacil.SelecionSQL = "SELECT POS_Devolucion2_Detalles.Codigo, 0-POS_Devolucion2_Detalles.Cantidad AS Cant, POS_Devolucion2_Detalles.PVenta\r\n                                                        FROM POS_Devolucion2_Detalles\r\n                                                        WHERE (((POS_Devolucion2_Detalles.Cantidad)>0));";
				adoFacil.Inicializar();
				for (int j = 0; j < adoFacil.CantRegistro; j++)
				{
					AdoProd.Nuevo();
					AdoProd.Registro("Codigo", adoFacil.Tabla.Rows[j]["Codigo"].ToString());
					AdoProd.Registro("Cant", adoFacil.Tabla.Rows[j]["Cant"].ToString());
					AdoProd.Registro("PVenta", adoFacil.Tabla.Rows[j]["PVenta"].ToString());
					AdoProd.SalvarMemoria();
				}
				AdoProd.ActualizarCambios();
				adoFacil.SelecionSQL = "SELECT Sum(POS.TotalEfectivo) AS PE, Sum(POS.TotalTransferencia) AS PT FROM POS;";
				adoFacil.Inicializar();
				decimal num5 = 0m;
				decimal num6 = 0m;
				if (adoFacil.Registro("PE") != "")
				{
					num5 = Convert.ToDecimal(adoFacil.Registro("PE"));
					num6 = Convert.ToDecimal(adoFacil.Registro("PT"));
				}
				adoFacil.SelecionSQL = "SELECT Sum(POS_Devolucion2.TotalEfectivo) AS DE, Sum(POS_Devolucion2.TotalTransferencia) AS DT FROM POS_Devolucion2;";
				adoFacil.Inicializar();
				decimal num7 = 0m;
				decimal num8 = 0m;
				if (adoFacil.Registro("DE") != "")
				{
					num7 = Convert.ToDecimal(adoFacil.Registro("DE"));
					num8 = Convert.ToDecimal(adoFacil.Registro("DT"));
				}
				((BaseEdit)txtTotalEfectivo).EditValue = num5 - num7;
				((BaseEdit)txtTotalTransferencia).EditValue = num6 - num8;
				adoFacil.SelecionSQL = "SELECT Cajero FROM Config;";
				adoFacil.Inicializar();
				((Control)(object)txtCajero).Text = adoFacil.Registro("Cajero");
			}
			else
			{
				MessageBox.Show("No hay Ventas en la Caja", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
			}
		}
		AdoProd.SelecionSQL = "SELECT CartasTecnicas.IdCartaTecnica, TEMP.Codigo, CartasTecnicas.Nombre, CartasTecnicas.PVenta, Sum(TEMP.Cant) AS SumaDeCant, IIf(CartasTecnicas.SalarioUnidad>0,CartasTecnicas.SalarioUnidad*Sum(TEMP.Cant),IIf(CartasTecnicas.SalarioPorciento>0,(Sum(TEMP.Cant)*CartasTecnicas.PVenta)*CartasTecnicas.SalarioPorciento/100,0)) AS Salario, CartasTecnicas.SalarioUnidad, CartasTecnicas.SalarioPorciento\r\n                                        FROM CartasTecnicas INNER JOIN TEMP ON CartasTecnicas.Codigo = TEMP.Codigo\r\n                                        GROUP BY CartasTecnicas.IdCartaTecnica, TEMP.Codigo, CartasTecnicas.Nombre, CartasTecnicas.PVenta, CartasTecnicas.SalarioUnidad, CartasTecnicas.SalarioPorciento\r\n                                        ORDER BY TEMP.Codigo;";
		AdoProd.Inicializar();
		for (int j = 0; j < AdoProd.CantRegistro; j++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[j]["IdCartaTecnica"], AdoProd.Tabla.Rows[j]["Codigo"], AdoProd.Tabla.Rows[j]["Nombre"], Convert.ToDecimal(AdoProd.Tabla.Rows[j]["PVenta"]), Convert.ToDecimal(AdoProd.Tabla.Rows[j]["SumaDeCant"]), 0, Convert.ToDecimal(AdoProd.Tabla.Rows[j]["Salario"]), Convert.ToDecimal(AdoProd.Tabla.Rows[j]["SalarioUnidad"]), Convert.ToDecimal(AdoProd.Tabla.Rows[j]["SalarioPorciento"]));
		}
		bHalarVenta.Enabled = dataGridView1.Rows.Count <= 0;
		CalcularTotales();
		((BaseEdit)txtTotalTransferencia).EditValue = Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue) - Convert.ToDecimal(((BaseEdit)txtTotalEfectivo).EditValue);
	}

	private void CalcularTotales()
	{
		decimal num = 0m;
		decimal num2 = 0m;
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			dataGridView1.Rows[i].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["PVenta"].Value) * Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
			num += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value.ToString());
			num2 += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Salario"].Value.ToString());
		}
		((BaseEdit)txtImporteTotal).EditValue = num;
		((BaseEdit)txtTOTAL).EditValue = num - Convert.ToDecimal(((BaseEdit)txtExtracciones).EditValue);
		((BaseEdit)txtSalarioTotal).EditValue = num2;
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		if (dataGridView1.Rows.Count == 0)
		{
			MessageBox.Show("No hay Venta que guardar, hálela primeramente", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
			return;
		}
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			if (Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value) <= 0m)
			{
				MessageBox.Show("Ningún producto puede tener una cantidad menor o igual que cero", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
				return;
			}
		}
		if (checkEditConsignacion.Checked)
		{
			if (((Control)(object)txtCliente).Text.Trim() == "")
			{
				dxErrorProvider1.SetError((Control)(object)txtCliente, "Teclee el nombre del Cliente");
				return;
			}
			if (((Control)(object)txtEntragado).Text.Trim() == "")
			{
				dxErrorProvider1.SetError((Control)(object)txtEntragado, "Teclee el nombre de a quien se le Entrega la Factura");
				return;
			}
		}
		if (checkEditInventariada.Checked && MessageBox.Show("¿ Está seguro que desea guardar esta Venta como ''Inventariada'' ?\nYa no podrá modificarla", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
		{
			return;
		}
		Ado1.SelecionSQL = "SELECT * FROM Ventas WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar();
		if (IdVenta == 0)
		{
			Ado1.Nuevo();
			Ado1.Registro("Pagado", "0");
		}
		Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
		Ado1.Registro("Departamento", ((BaseEdit)txtDpto).EditValue.ToString());
		Ado1.Registro("Inventariada", ((BaseEdit)checkEditInventariada).EditValue.ToString());
		Ado1.Registro("Observaciones", ((Control)(object)txtObservaciones).Text.Trim());
		Ado1.Registro("TotalEfectivo", ((BaseEdit)txtTotalEfectivo).EditValue.ToString());
		Ado1.Registro("TotalTransferencia", ((BaseEdit)txtTotalTransferencia).EditValue.ToString());
		Ado1.Registro("Cajero", ((Control)(object)txtCajero).Text);
		Ado1.Salvar();
		if (IdVenta == 0)
		{
			Ado1.SelecionSQL = "SELECT MAX(IdVenta) AS Ultima FROM Ventas";
			Ado1.Inicializar();
			IdVenta = Convert.ToInt32(Ado1.Registro(0));
		}
		Ado1.SelecionSQL = "DELETE FROM Ventas_Detalle WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar_NoKey();
		Ado1.SelecionSQL = "SELECT * FROM Ventas_Detalle WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar_NoKey();
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			Ado1.Nuevo();
			Ado1.Registro("IdVenta", IdVenta.ToString());
			Ado1.Registro("IdCartaTecnica", dataGridView1.Rows[i].Cells["IdCartaTecnica"].Value.ToString());
			Ado1.Registro("PVenta", dataGridView1.Rows[i].Cells["PVenta"].Value.ToString());
			Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
			Ado1.Registro("Salario", dataGridView1.Rows[i].Cells["Salario"].Value.ToString());
			Ado1.SalvarMemoria();
		}
		Ado1.ActualizarCambios();
		Ado1.SelecionSQL = "DELETE FROM Ventas_Extracciones WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar_NoKey();
		Ado1.SelecionSQL = "SELECT * FROM Ventas_Extracciones WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar_NoKey();
		for (int i = 0; i < dataGridView2.Rows.Count; i++)
		{
			Ado1.Nuevo();
			Ado1.Registro("IdVenta", IdVenta.ToString());
			Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
			Ado1.Registro("Tipo", dataGridView2.Rows[i].Cells["Tipo"].Value.ToString());
			Ado1.Registro("Cantidad", dataGridView2.Rows[i].Cells["Monto"].Value.ToString());
			Ado1.Registro("Observaciones", dataGridView2.Rows[i].Cells["Nota"].Value.ToString());
			Ado1.SalvarMemoria();
		}
		Ado1.ActualizarCambios();
		Ado1.SelecionSQL = "SELECT * FROM Ventas_BilletesMonedas WHERE IdVenta=0";
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			Ado1.SelecionSQL = "UPDATE Ventas_BilletesMonedas SET IdVenta = " + IdVenta + " WHERE IdVenta = 0;";
			Ado1.Inicializar();
		}
		if (checkEditInventariada.Checked)
		{
			AdoProd.SelecionSQL = "SELECT Diferencia FROM ComprobarExistencias WHERE IdVenta=" + IdVenta + " AND Diferencia<0";
			AdoProd.Inicializar();
			if (AdoProd.CantRegistro > 0)
			{
				Ado1.SelecionSQL = "SELECT * FROM Ventas WHERE IdVenta=" + IdVenta;
				Ado1.Inicializar();
				Ado1.Registro("Inventariada", "False");
				Ado1.Salvar();
				MessageBox.Show("No se puede guardar esta Venta como Inventariada porque hay Productos que no tienen Existencia suficiente", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
				Ventas_ProductosRebajados ventas_ProductosRebajados = new Ventas_ProductosRebajados(IdVenta);
				ventas_ProductosRebajados.ShowDialog();
			}
			else
			{
				AdoProd.SelecionSQL = "DELETE FROM Ventas_Detalle_Codigos WHERE IdVenta=" + IdVenta;
				AdoProd.Inicializar();
				AdoProd.SelecionSQL = "INSERT INTO Ventas_Detalle_Codigos ( IdVenta, IdCartaTecnica, Departamento, Codigo, Cantidad )\r\n                                            SELECT Ventas_Detalle.IdVenta, Ventas_Detalle.IdCartaTecnica, CartasTecnicas_Detalle.Departamento, CartasTecnicas_Detalle.Codigo, CartasTecnicas_Detalle.Cantidad\r\n                                            FROM CartasTecnicas_Detalle INNER JOIN Ventas_Detalle ON CartasTecnicas_Detalle.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica\r\n                                            WHERE (((Ventas_Detalle.IdVenta)=" + IdVenta + "));";
				AdoProd.Inicializar();
			}
		}
		DialogResult = DialogResult.OK;
	}

	private void Ventas_Nueva_FormClosing(object sender, FormClosingEventArgs e)
	{
		if (IdVenta == 0 && dataGridView1.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea salir sin guardar la Venta ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
		{
			e.Cancel = true;
		}
		if (IdVenta == 0)
		{
			AdoProd.SelecionSQL = "DELETE FROM Ventas_BilletesMonedas WHERE IdVenta=0";
			AdoProd.Inicializar();
		}
	}

	private void bImprimir_Click(object sender, EventArgs e)
	{
		//IL_0021: Unknown result type (might be due to invalid IL or missing references)
		//IL_0027: Expected Obj, but got Unknown
		if (dataGridView1.Rows.Count > 0)
		{
			Application val = (Application)new ApplicationClass();
			object missing = Type.Missing;
			object obj = true;
			Documents documents = ((_Application)val).Documents;
			object obj2 = missing;
			object obj3 = missing;
			object obj4 = missing;
			object obj5 = missing;
			documents.Add(ref obj2, ref obj3, ref obj4, ref obj5);
			((_Application)val).Visible = true;
			((_Application)val).Selection.InsertAfter("VENTA - " + txtNo.Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("FECHA: " + txtFecha.DateTime.ToLongDateString().ToUpper() + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("DEPARTAMENTO: " + ((Control)(object)txtDpto).Text + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("CAJERO: " + ((Control)(object)txtCajero).Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			string text = "Código*Descripción*P. Venta*Cantidad*Importe\n";
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				string text2 = text;
				text = text2 + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + "*" + dataGridView1.Rows[i].Cells["Nombre"].Value.ToString().Replace("*", "") + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["PVenta"].Value).ToString("c") + "*" + dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString() + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value).ToString("c") + "\n";
			}
			text = text + "***TOTAL*" + ((Control)(object)txtImporteTotal).Text + "\n";
			((_Application)val).Selection.InsertAfter(text);
			object obj6 = "*";
			((_Application)val).Selection.ConvertToTable(ref obj6, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref obj, ref missing, ref missing, ref missing, ref missing, ref missing, ref obj);
			((_Application)val).Selection.Start = 0;
			((_Application)val).Selection.End = 0;
			((_Application)val).PrintPreview = true;
		}
	}

	private void dataGridView1_CellValueChanged(object sender, DataGridViewCellEventArgs e)
	{
		if (dataGridView1.Rows.Count <= 0)
		{
			return;
		}
		if (e.ColumnIndex == 3)
		{
			try
			{
				dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value.ToString().Replace("$", ""));
				if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value) < 0m)
				{
					dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value = 0;
				}
			}
			catch
			{
				dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value = 0;
			}
		}
		if (e.ColumnIndex == 4)
		{
			try
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = Math.Round(Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value), 4);
				if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value) < 0m)
				{
					dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 0;
				}
			}
			catch
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 0;
			}
		}
		dataGridView1.Rows[e.RowIndex].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value) * Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value);
		if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["SalarioUnidad"].Value) > 0m)
		{
			dataGridView1.Rows[e.RowIndex].Cells["Salario"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["SalarioUnidad"].Value) * Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value);
		}
		else if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["SalarioPorciento"].Value) > 0m)
		{
			dataGridView1.Rows[e.RowIndex].Cells["Salario"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["SalarioPorciento"].Value) * Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Importe"].Value) / 100m;
		}
		CalcularTotales();
	}

	private void dataGridView1_UserDeletedRow(object sender, DataGridViewRowEventArgs e)
	{
		CalcularTotales();
	}

	private void agregarProductoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Agregar_CartaTecnica agregar_CartaTecnica = new Agregar_CartaTecnica(ImportarP: false);
		if (agregar_CartaTecnica.ShowDialog() == DialogResult.OK)
		{
			AdoProd.SelecionSQL = "SELECT PVenta, PCosto, SalarioUnidad, SalarioPorciento FROM ConsultaCartaTecnica WHERE IdCartaTecnica=" + ((BaseEdit)agregar_CartaTecnica.txtCartaTecnica).EditValue.ToString();
			AdoProd.Inicializar();
			dataGridView1.Rows.Add(((BaseEdit)agregar_CartaTecnica.txtCartaTecnica).EditValue.ToString(), agregar_CartaTecnica.txtCartaTecnica.GetColumnValue("Codigo"), ((Control)(object)agregar_CartaTecnica.txtCartaTecnica).Text, Convert.ToDecimal(AdoProd.Registro("PVenta")), Convert.ToDecimal(((BaseEdit)agregar_CartaTecnica.txtCantidad).EditValue), 0, 0, Convert.ToDecimal(AdoProd.Registro("SalarioUnidad")), Convert.ToDecimal(AdoProd.Registro("SalarioPorciento")));
			CalcularTotales();
		}
	}

	private void dataGridView1_KeyDown(object sender, KeyEventArgs e)
	{
		if (Editar && e.KeyCode == Keys.Return)
		{
			agregarProductoToolStripMenuItem_Click(sender, e);
		}
	}

	private void checkEditConsignacion_CheckedChanged(object sender, EventArgs e)
	{
		labelCliente.Visible = checkEditConsignacion.Checked;
		((Control)(object)txtCliente).Visible = checkEditConsignacion.Checked;
		labelEntragado.Visible = checkEditConsignacion.Checked;
		((Control)(object)txtEntragado).Visible = checkEditConsignacion.Checked;
	}

	private void bArqueo_Click(object sender, EventArgs e)
	{
		ArqueoCUP arqueoCUP = new ArqueoCUP(IdVenta, Convert.ToDecimal(((BaseEdit)txtTOTAL).EditValue));
		arqueoCUP.ShowDialog();
	}

	private void exportarPDFToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (Ado1.CantRegistro <= 0)
		{
		}
	}

	private void pl_CreateReportHeaderArea(object sender, CreateAreaEventArgs e)
	{
		TextBrick val = e.Graph.DrawString("Extracciones", Color.Black, new RectangleF(0f, 0f, 620f, 50f), (BorderSide)0);
		val.Font = new Font(FontFamily.GenericSansSerif, 14f, FontStyle.Bold);
		TextBrick val2 = e.Graph.DrawString("Fecha: " + txtFecha.DateTime.ToShortDateString(), Color.Black, new RectangleF(0f, 30f, 620f, 30f), (BorderSide)0);
		val2.Font = new Font(FontFamily.GenericSansSerif, 12f, FontStyle.Regular);
	}

	private void imprimirToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (Ado1.CantRegistro <= 0)
		{
		}
	}

	private void nuevaToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Extracciones_Nuevo extracciones_Nuevo = new Extracciones_Nuevo(0m, "");
		if (extracciones_Nuevo.ShowDialog() == DialogResult.OK)
		{
			dataGridView2.Rows.Add(dataGridView2.Rows.Count + 1, ((Control)(object)extracciones_Nuevo.txtTipo).Text, Convert.ToDecimal(((BaseEdit)extracciones_Nuevo.txtCantidad).EditValue), ((Control)(object)extracciones_Nuevo.txtObservaciones).Text.Trim());
			CalcularExtracciones();
		}
	}

	private void modificarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (dataGridView2.Rows.Count > 0)
		{
			decimal cantidadP = Convert.ToInt32(dataGridView2.Rows[dataGridView2.SelectedCells[0].RowIndex].Cells["Monto"].Value);
			string notaP = dataGridView2.Rows[dataGridView2.SelectedCells[0].RowIndex].Cells["Nota"].Value.ToString();
			Extracciones_Nuevo extracciones_Nuevo = new Extracciones_Nuevo(cantidadP, notaP);
			if (extracciones_Nuevo.ShowDialog() == DialogResult.OK)
			{
				dataGridView2.Rows[dataGridView2.SelectedCells[0].RowIndex].Cells["Tipo"].Value = ((Control)(object)extracciones_Nuevo.txtTipo).Text;
				dataGridView2.Rows[dataGridView2.SelectedCells[0].RowIndex].Cells["Monto"].Value = ((BaseEdit)extracciones_Nuevo.txtCantidad).EditValue;
				dataGridView2.Rows[dataGridView2.SelectedCells[0].RowIndex].Cells["Nota"].Value = ((Control)(object)extracciones_Nuevo.txtObservaciones).Text.Trim();
			}
			CalcularExtracciones();
		}
	}

	private void eliminarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (dataGridView2.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea Eliminar esta Extracción ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
		{
			dataGridView2.Rows.RemoveAt(dataGridView2.SelectedCells[0].RowIndex);
			for (int i = 0; i < dataGridView2.Rows.Count; i++)
			{
				dataGridView2.Rows[i].Cells["Id"].Value = i + 1;
			}
			CalcularExtracciones();
		}
	}

	private void CalcularExtracciones()
	{
		decimal num = 0m;
		for (int i = 0; i < dataGridView2.Rows.Count; i++)
		{
			num += Convert.ToDecimal(dataGridView2.Rows[i].Cells["Monto"].Value);
		}
		((BaseEdit)txtExtracciones).EditValue = num;
		((BaseEdit)txtTOTAL).EditValue = Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue) - num;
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
		//IL_003d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0047: Expected Obj, but got Unknown
		//IL_009b: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a5: Expected Obj, but got Unknown
		//IL_00bc: Unknown result type (might be due to invalid IL or missing references)
		//IL_00c6: Expected Obj, but got Unknown
		//IL_00c7: Unknown result type (might be due to invalid IL or missing references)
		//IL_00d1: Expected Obj, but got Unknown
		//IL_00dd: Unknown result type (might be due to invalid IL or missing references)
		//IL_00e7: Expected Obj, but got Unknown
		//IL_0217: Unknown result type (might be due to invalid IL or missing references)
		//IL_0221: Expected Obj, but got Unknown
		//IL_0243: Unknown result type (might be due to invalid IL or missing references)
		//IL_024d: Expected Obj, but got Unknown
		//IL_0259: Unknown result type (might be due to invalid IL or missing references)
		//IL_0263: Expected Obj, but got Unknown
		//IL_0264: Unknown result type (might be due to invalid IL or missing references)
		//IL_026e: Expected Obj, but got Unknown
		//IL_026f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0279: Expected Obj, but got Unknown
		//IL_0285: Unknown result type (might be due to invalid IL or missing references)
		//IL_028f: Expected Obj, but got Unknown
		//IL_02a1: Unknown result type (might be due to invalid IL or missing references)
		//IL_02ab: Expected Obj, but got Unknown
		//IL_02b7: Unknown result type (might be due to invalid IL or missing references)
		//IL_02c1: Expected Obj, but got Unknown
		//IL_02d8: Unknown result type (might be due to invalid IL or missing references)
		//IL_02e2: Expected Obj, but got Unknown
		//IL_02e3: Unknown result type (might be due to invalid IL or missing references)
		//IL_02ed: Expected Obj, but got Unknown
		//IL_04dd: Unknown result type (might be due to invalid IL or missing references)
		//IL_04e3: Expected Obj, but got Unknown
		//IL_050b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0511: Expected Obj, but got Unknown
		//IL_0ce8: Unknown result type (might be due to invalid IL or missing references)
		//IL_0cee: Expected Obj, but got Unknown
		//IL_0d1b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0d21: Expected Obj, but got Unknown
		//IL_21e7: Unknown result type (might be due to invalid IL or missing references)
		//IL_21ed: Expected Obj, but got Unknown
		//IL_2312: Unknown result type (might be due to invalid IL or missing references)
		//IL_2318: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle3 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle4 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle5 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Ventas_Nueva));
		this.txtFecha = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtNo = new System.Windows.Forms.Label();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.agregarProductoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bArqueo = new System.Windows.Forms.Button();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtCajero = new TextEdit();
		this.label7 = new System.Windows.Forms.Label();
		this.label2 = new System.Windows.Forms.Label();
		this.txtImporteTotal = new TextEdit();
		this.txtDpto = new LookUpEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.checkEditInventariada = new CheckEdit();
		this.tabControl1 = new System.Windows.Forms.TabControl();
		this.tabPage1 = new System.Windows.Forms.TabPage();
		this.dataGridView1 = new System.Windows.Forms.DataGridView();
		this.IdCartaTecnica = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Codigo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Nombre = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.PVenta = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Cantidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Importe = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Salario = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.SalarioUnidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.SalarioPorciento = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.tabPage3 = new System.Windows.Forms.TabPage();
		this.dataGridView2 = new System.Windows.Forms.DataGridView();
		this.Id = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Tipo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Monto = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Nota = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.contextMenuStrip2 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.exportarPDFToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem3 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.tabPage2 = new System.Windows.Forms.TabPage();
		this.txtObservaciones = new MemoEdit();
		this.bImprimir = new System.Windows.Forms.Button();
		this.bHalarVenta = new System.Windows.Forms.Button();
		this.label6 = new System.Windows.Forms.Label();
		this.txtTotalTransferencia = new TextEdit();
		this.label5 = new System.Windows.Forms.Label();
		this.txtTotalEfectivo = new TextEdit();
		this.checkEditConsignacion = new CheckEdit();
		this.txtCliente = new ComboBoxEdit();
		this.labelCliente = new System.Windows.Forms.Label();
		this.txtEntragado = new ComboBoxEdit();
		this.labelEntragado = new System.Windows.Forms.Label();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.label4 = new System.Windows.Forms.Label();
		this.txtSalarioTotal = new TextEdit();
		this.openFileDialog1 = new System.Windows.Forms.OpenFileDialog();
		this.label8 = new System.Windows.Forms.Label();
		this.txtExtracciones = new TextEdit();
		this.txtTOTAL = new TextEdit();
		this.label9 = new System.Windows.Forms.Label();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtCajero.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).BeginInit();
		this.tabControl1.SuspendLayout();
		this.tabPage1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).BeginInit();
		this.tabPage3.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.dataGridView2).BeginInit();
		this.contextMenuStrip2.SuspendLayout();
		this.tabPage2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtTotalTransferencia.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtTotalEfectivo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditConsignacion.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCliente.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtEntragado.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtSalarioTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtExtracciones.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtTOTAL.Properties).BeginInit();
		base.SuspendLayout();
		((BaseEdit)this.txtFecha).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFecha).Location = new System.Drawing.Point(12, 48);
		((System.Windows.Forms.Control)(object)this.txtFecha).Name = "txtFecha";
		((RepositoryItemTextEdit)this.txtFecha.Properties).AllowNullInput = (DefaultBoolean)1;
		((RepositoryItemButtonEdit)this.txtFecha.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemButtonEdit)this.txtFecha.Properties.VistaTimeProperties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtFecha).Size = new System.Drawing.Size(103, 20);
		((System.Windows.Forms.Control)(object)this.txtFecha).TabIndex = 8;
		((BaseEdit)this.txtFecha).TabStop = false;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(9, 32);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(37, 13);
		this.label1.TabIndex = 7;
		this.label1.Text = "Fecha";
		this.txtNo.AutoSize = true;
		this.txtNo.Font = new System.Drawing.Font("Microsoft Sans Serif", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtNo.Location = new System.Drawing.Point(9, 9);
		this.txtNo.Name = "txtNo";
		this.txtNo.Size = new System.Drawing.Size(80, 16);
		this.txtNo.TabIndex = 6;
		this.txtNo.Text = "No. [Nueva]";
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[1] { this.agregarProductoToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(232, 26);
		this.agregarProductoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.agregarProductoToolStripMenuItem.Name = "agregarProductoToolStripMenuItem";
		this.agregarProductoToolStripMenuItem.ShortcutKeyDisplayString = "[Enter]";
		this.agregarProductoToolStripMenuItem.Size = new System.Drawing.Size(231, 22);
		this.agregarProductoToolStripMenuItem.Text = "Agregar Carta Técnica";
		this.agregarProductoToolStripMenuItem.Click += new System.EventHandler(this.agregarProductoToolStripMenuItem_Click);
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.bArqueo);
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Controls.Add((System.Windows.Forms.Control)(object)this.txtCajero);
		this.panel1.Controls.Add(this.label7);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 624);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(954, 47);
		this.panel1.TabIndex = 10;
		this.bArqueo.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bArqueo.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bArqueo.Image = OptimaVentas.Properties.Resources.CalculatorHS;
		this.bArqueo.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bArqueo.Location = new System.Drawing.Point(12, 9);
		this.bArqueo.Name = "bArqueo";
		this.bArqueo.Size = new System.Drawing.Size(93, 28);
		this.bArqueo.TabIndex = 60;
		this.bArqueo.TabStop = false;
		this.bArqueo.Text = "Arqueo";
		this.bArqueo.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bArqueo.UseVisualStyleBackColor = true;
		this.bArqueo.Click += new System.EventHandler(this.bArqueo_Click);
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(857, 9);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		((System.Windows.Forms.Control)(object)this.txtCajero).Location = new System.Drawing.Point(192, 14);
		((System.Windows.Forms.Control)(object)this.txtCajero).Name = "txtCajero";
		this.txtCajero.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtCajero.Properties.MaxLength = 50;
		((RepositoryItem)this.txtCajero.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtCajero).Size = new System.Drawing.Size(221, 20);
		((System.Windows.Forms.Control)(object)this.txtCajero).TabIndex = 46;
		((System.Windows.Forms.Control)(object)this.txtCajero).Visible = false;
		this.label7.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.label7.AutoSize = true;
		this.label7.Location = new System.Drawing.Point(149, 17);
		this.label7.Name = "label7";
		this.label7.Size = new System.Drawing.Size(37, 13);
		this.label7.TabIndex = 45;
		this.label7.Text = "Cajero";
		this.label7.Visible = false;
		this.label2.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(638, 569);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(69, 13);
		this.label2.TabIndex = 15;
		this.label2.Text = "Importe Total";
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val = this.txtImporteTotal;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Location = new System.Drawing.Point(713, 564);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Name = "txtImporteTotal";
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtImporteTotal.Properties.Mask.EditMask = "c";
		this.txtImporteTotal.Properties.Mask.MaskType = (MaskType)3;
		this.txtImporteTotal.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtImporteTotal.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Size = new System.Drawing.Size(109, 22);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).TabIndex = 14;
		((BaseEdit)this.txtImporteTotal).TabStop = false;
		((System.Windows.Forms.Control)(object)this.txtDpto).Location = new System.Drawing.Point(121, 48);
		((System.Windows.Forms.Control)(object)this.txtDpto).Name = "txtDpto";
		((RepositoryItemButtonEdit)this.txtDpto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtDpto.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Departamento", "Departamento")
		});
		((RepositoryItem)this.txtDpto.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtDpto.Properties).ShowFooter = false;
		this.txtDpto.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(292, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 9;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtDpto_EditValueChanged);
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(118, 32);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(74, 13);
		this.label3.TabIndex = 19;
		this.label3.Text = "Departamento";
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Location = new System.Drawing.Point(773, 24);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Name = "checkEditInventariada";
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Options.UseFont = true;
		this.checkEditInventariada.Properties.Caption = "Inventariada";
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Size = new System.Drawing.Size(118, 24);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).TabIndex = 20;
		((BaseEdit)this.checkEditInventariada).TabStop = false;
		this.tabControl1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.tabControl1.Controls.Add(this.tabPage1);
		this.tabControl1.Controls.Add(this.tabPage3);
		this.tabControl1.Controls.Add(this.tabPage2);
		this.tabControl1.Location = new System.Drawing.Point(12, 74);
		this.tabControl1.Name = "tabControl1";
		this.tabControl1.SelectedIndex = 0;
		this.tabControl1.Size = new System.Drawing.Size(930, 484);
		this.tabControl1.TabIndex = 21;
		this.tabPage1.Controls.Add(this.dataGridView1);
		this.tabPage1.Location = new System.Drawing.Point(4, 22);
		this.tabPage1.Name = "tabPage1";
		this.tabPage1.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage1.Size = new System.Drawing.Size(922, 458);
		this.tabPage1.TabIndex = 0;
		this.tabPage1.Text = "Productos";
		this.tabPage1.UseVisualStyleBackColor = true;
		this.dataGridView1.AllowUserToAddRows = false;
		this.dataGridView1.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
		this.dataGridView1.Columns.AddRange(this.IdCartaTecnica, this.Codigo, this.Nombre, this.PVenta, this.Cantidad, this.Importe, this.Salario, this.SalarioUnidad, this.SalarioPorciento);
		this.dataGridView1.ContextMenuStrip = this.contextMenuStrip1;
		this.dataGridView1.Dock = System.Windows.Forms.DockStyle.Fill;
		this.dataGridView1.EditMode = System.Windows.Forms.DataGridViewEditMode.EditOnEnter;
		this.dataGridView1.Location = new System.Drawing.Point(3, 3);
		this.dataGridView1.Name = "dataGridView1";
		this.dataGridView1.Size = new System.Drawing.Size(916, 452);
		this.dataGridView1.TabIndex = 9;
		this.dataGridView1.CellValueChanged += new System.Windows.Forms.DataGridViewCellEventHandler(this.dataGridView1_CellValueChanged);
		this.dataGridView1.UserDeletedRow += new System.Windows.Forms.DataGridViewRowEventHandler(this.dataGridView1_UserDeletedRow);
		this.dataGridView1.KeyDown += new System.Windows.Forms.KeyEventHandler(this.dataGridView1_KeyDown);
		this.IdCartaTecnica.HeaderText = "IdCartaTecnica";
		this.IdCartaTecnica.Name = "IdCartaTecnica";
		this.IdCartaTecnica.ReadOnly = true;
		this.IdCartaTecnica.Visible = false;
		this.Codigo.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Codigo.HeaderText = "Código";
		this.Codigo.Name = "Codigo";
		this.Codigo.ReadOnly = true;
		this.Codigo.Width = 65;
		this.Nombre.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.Fill;
		this.Nombre.HeaderText = "Descripción";
		this.Nombre.Name = "Nombre";
		this.Nombre.ReadOnly = true;
		this.PVenta.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle.Format = "c";
		this.PVenta.DefaultCellStyle = dataGridViewCellStyle;
		this.PVenta.HeaderText = "PVenta";
		this.PVenta.Name = "PVenta";
		this.PVenta.Width = 67;
		this.Cantidad.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle2.Format = "n4";
		this.Cantidad.DefaultCellStyle = dataGridViewCellStyle2;
		this.Cantidad.HeaderText = "Cantidad";
		this.Cantidad.Name = "Cantidad";
		this.Cantidad.Width = 74;
		this.Importe.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle3.Format = "c";
		this.Importe.DefaultCellStyle = dataGridViewCellStyle3;
		this.Importe.HeaderText = "Importe";
		this.Importe.Name = "Importe";
		this.Importe.ReadOnly = true;
		this.Importe.Width = 67;
		this.Salario.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle4.Format = "c";
		this.Salario.DefaultCellStyle = dataGridViewCellStyle4;
		this.Salario.HeaderText = "Salario";
		this.Salario.Name = "Salario";
		this.Salario.ReadOnly = true;
		this.Salario.Width = 64;
		this.SalarioUnidad.HeaderText = "SalarioUnidad";
		this.SalarioUnidad.Name = "SalarioUnidad";
		this.SalarioUnidad.ReadOnly = true;
		this.SalarioUnidad.Visible = false;
		this.SalarioPorciento.HeaderText = "SalarioPorciento";
		this.SalarioPorciento.Name = "SalarioPorciento";
		this.SalarioPorciento.ReadOnly = true;
		this.SalarioPorciento.Visible = false;
		this.tabPage3.Controls.Add(this.dataGridView2);
		this.tabPage3.Location = new System.Drawing.Point(4, 22);
		this.tabPage3.Name = "tabPage3";
		this.tabPage3.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage3.Size = new System.Drawing.Size(922, 458);
		this.tabPage3.TabIndex = 2;
		this.tabPage3.Text = "Extracciones";
		this.tabPage3.UseVisualStyleBackColor = true;
		this.dataGridView2.AllowUserToAddRows = false;
		this.dataGridView2.AllowUserToDeleteRows = false;
		this.dataGridView2.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
		this.dataGridView2.Columns.AddRange(this.Id, this.Tipo, this.Monto, this.Nota);
		this.dataGridView2.ContextMenuStrip = this.contextMenuStrip2;
		this.dataGridView2.Dock = System.Windows.Forms.DockStyle.Fill;
		this.dataGridView2.EditMode = System.Windows.Forms.DataGridViewEditMode.EditOnEnter;
		this.dataGridView2.Location = new System.Drawing.Point(3, 3);
		this.dataGridView2.Name = "dataGridView2";
		this.dataGridView2.ReadOnly = true;
		this.dataGridView2.Size = new System.Drawing.Size(916, 452);
		this.dataGridView2.TabIndex = 10;
		this.Id.HeaderText = "Id";
		this.Id.Name = "Id";
		this.Id.ReadOnly = true;
		this.Id.Visible = false;
		this.Tipo.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Tipo.HeaderText = "Tipo";
		this.Tipo.Name = "Tipo";
		this.Tipo.ReadOnly = true;
		this.Tipo.Width = 53;
		this.Monto.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle5.Format = "c";
		this.Monto.DefaultCellStyle = dataGridViewCellStyle5;
		this.Monto.HeaderText = "Cantidad";
		this.Monto.Name = "Monto";
		this.Monto.ReadOnly = true;
		this.Monto.Width = 74;
		this.Nota.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.Fill;
		this.Nota.HeaderText = "Observaciones";
		this.Nota.Name = "Nota";
		this.Nota.ReadOnly = true;
		this.contextMenuStrip2.Items.AddRange(new System.Windows.Forms.ToolStripItem[7] { this.nuevaToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem1, this.exportarPDFToolStripMenuItem, this.imprimirToolStripMenuItem, this.toolStripMenuItem3, this.eliminarToolStripMenuItem });
		this.contextMenuStrip2.Name = "contextMenuStrip1";
		this.contextMenuStrip2.Size = new System.Drawing.Size(143, 126);
		this.nuevaToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevaToolStripMenuItem.Name = "nuevaToolStripMenuItem";
		this.nuevaToolStripMenuItem.Size = new System.Drawing.Size(142, 22);
		this.nuevaToolStripMenuItem.Text = "Nueva";
		this.nuevaToolStripMenuItem.Click += new System.EventHandler(this.nuevaToolStripMenuItem_Click);
		this.modificarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.EditTableHS;
		this.modificarToolStripMenuItem.Name = "modificarToolStripMenuItem";
		this.modificarToolStripMenuItem.Size = new System.Drawing.Size(142, 22);
		this.modificarToolStripMenuItem.Text = "Modificar";
		this.modificarToolStripMenuItem.Click += new System.EventHandler(this.modificarToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(139, 6);
		this.toolStripMenuItem1.Visible = false;
		this.exportarPDFToolStripMenuItem.Image = OptimaVentas.Properties.Resources.MicrosoftEdgePDF_targetsize_32;
		this.exportarPDFToolStripMenuItem.Name = "exportarPDFToolStripMenuItem";
		this.exportarPDFToolStripMenuItem.Size = new System.Drawing.Size(142, 22);
		this.exportarPDFToolStripMenuItem.Text = "Exportar PDF";
		this.exportarPDFToolStripMenuItem.Visible = false;
		this.exportarPDFToolStripMenuItem.Click += new System.EventHandler(this.exportarPDFToolStripMenuItem_Click);
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(142, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir";
		this.imprimirToolStripMenuItem.Visible = false;
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		this.toolStripMenuItem3.Name = "toolStripMenuItem3";
		this.toolStripMenuItem3.Size = new System.Drawing.Size(139, 6);
		this.eliminarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.eliminarToolStripMenuItem.Name = "eliminarToolStripMenuItem";
		this.eliminarToolStripMenuItem.Size = new System.Drawing.Size(142, 22);
		this.eliminarToolStripMenuItem.Text = "Eliminar";
		this.eliminarToolStripMenuItem.Click += new System.EventHandler(this.eliminarToolStripMenuItem_Click);
		this.tabPage2.Controls.Add((System.Windows.Forms.Control)(object)this.txtObservaciones);
		this.tabPage2.Location = new System.Drawing.Point(4, 22);
		this.tabPage2.Name = "tabPage2";
		this.tabPage2.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage2.Size = new System.Drawing.Size(922, 458);
		this.tabPage2.TabIndex = 1;
		this.tabPage2.Text = "Observaciones";
		this.tabPage2.UseVisualStyleBackColor = true;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Location = new System.Drawing.Point(3, 3);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Name = "txtObservaciones";
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Options.UseFont = true;
		((RepositoryItemTextEdit)this.txtObservaciones.Properties).CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Size = new System.Drawing.Size(916, 452);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).TabIndex = 0;
		this.bImprimir.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImprimir.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bImprimir.Image = OptimaVentas.Properties.Resources.print;
		this.bImprimir.Location = new System.Drawing.Point(897, 20);
		this.bImprimir.Name = "bImprimir";
		this.bImprimir.Size = new System.Drawing.Size(45, 36);
		this.bImprimir.TabIndex = 17;
		this.bImprimir.TabStop = false;
		this.bImprimir.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bImprimir.UseVisualStyleBackColor = true;
		this.bImprimir.Click += new System.EventHandler(this.bImprimir_Click);
		this.bHalarVenta.Enabled = false;
		this.bHalarVenta.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bHalarVenta.Image = OptimaVentas.Properties.Resources.halar;
		this.bHalarVenta.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bHalarVenta.Location = new System.Drawing.Point(291, 6);
		this.bHalarVenta.Name = "bHalarVenta";
		this.bHalarVenta.Size = new System.Drawing.Size(122, 36);
		this.bHalarVenta.TabIndex = 16;
		this.bHalarVenta.TabStop = false;
		this.bHalarVenta.Text = "Halar Venta";
		this.bHalarVenta.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bHalarVenta.UseVisualStyleBackColor = true;
		this.bHalarVenta.Click += new System.EventHandler(this.bHalarVenta_Click);
		this.label6.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.label6.AutoSize = true;
		this.label6.Location = new System.Drawing.Point(111, 597);
		this.label6.Name = "label6";
		this.label6.Size = new System.Drawing.Size(77, 13);
		this.label6.TabIndex = 37;
		this.label6.Text = "Transferencias";
		((System.Windows.Forms.Control)(object)this.txtTotalTransferencia).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		TextEdit val2 = this.txtTotalTransferencia;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTotalTransferencia).Location = new System.Drawing.Point(12, 592);
		((System.Windows.Forms.Control)(object)this.txtTotalTransferencia).Name = "txtTotalTransferencia";
		((RepositoryItem)this.txtTotalTransferencia.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtTotalTransferencia.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtTotalTransferencia.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtTotalTransferencia.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTotalTransferencia.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTotalTransferencia.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtTotalTransferencia.Properties.Mask.EditMask = "c";
		this.txtTotalTransferencia.Properties.Mask.MaskType = (MaskType)3;
		this.txtTotalTransferencia.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtTotalTransferencia.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtTotalTransferencia).Size = new System.Drawing.Size(93, 22);
		((System.Windows.Forms.Control)(object)this.txtTotalTransferencia).TabIndex = 36;
		((BaseEdit)this.txtTotalTransferencia).TabStop = false;
		this.label5.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.label5.AutoSize = true;
		this.label5.Location = new System.Drawing.Point(111, 569);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(46, 13);
		this.label5.TabIndex = 35;
		this.label5.Text = "Efectivo";
		((System.Windows.Forms.Control)(object)this.txtTotalEfectivo).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		TextEdit val3 = this.txtTotalEfectivo;
		bits = new int[4];
		((BaseEdit)val3).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTotalEfectivo).Location = new System.Drawing.Point(12, 564);
		((System.Windows.Forms.Control)(object)this.txtTotalEfectivo).Name = "txtTotalEfectivo";
		((RepositoryItem)this.txtTotalEfectivo.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtTotalEfectivo.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtTotalEfectivo.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtTotalEfectivo.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTotalEfectivo.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTotalEfectivo.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtTotalEfectivo.Properties.Mask.EditMask = "c";
		this.txtTotalEfectivo.Properties.Mask.MaskType = (MaskType)3;
		this.txtTotalEfectivo.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtTotalEfectivo.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtTotalEfectivo).Size = new System.Drawing.Size(93, 22);
		((System.Windows.Forms.Control)(object)this.txtTotalEfectivo).TabIndex = 34;
		((BaseEdit)this.txtTotalEfectivo).TabStop = false;
		((System.Windows.Forms.Control)(object)this.checkEditConsignacion).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditConsignacion).Location = new System.Drawing.Point(773, 54);
		((System.Windows.Forms.Control)(object)this.checkEditConsignacion).Name = "checkEditConsignacion";
		((RepositoryItem)this.checkEditConsignacion.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.checkEditConsignacion.Properties).Appearance.Options.UseFont = true;
		this.checkEditConsignacion.Properties.Caption = "Consignación";
		((System.Windows.Forms.Control)(object)this.checkEditConsignacion).Size = new System.Drawing.Size(118, 24);
		((System.Windows.Forms.Control)(object)this.checkEditConsignacion).TabIndex = 38;
		((BaseEdit)this.checkEditConsignacion).TabStop = false;
		((System.Windows.Forms.Control)(object)this.checkEditConsignacion).Visible = false;
		this.checkEditConsignacion.CheckedChanged += new System.EventHandler(this.checkEditConsignacion_CheckedChanged);
		((System.Windows.Forms.Control)(object)this.txtCliente).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		((System.Windows.Forms.Control)(object)this.txtCliente).Location = new System.Drawing.Point(518, 12);
		((System.Windows.Forms.Control)(object)this.txtCliente).Name = "txtCliente";
		((RepositoryItemButtonEdit)this.txtCliente.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemTextEdit)this.txtCliente.Properties).MaxLength = 50;
		((System.Windows.Forms.Control)(object)this.txtCliente).Size = new System.Drawing.Size(212, 20);
		((System.Windows.Forms.Control)(object)this.txtCliente).TabIndex = 40;
		((System.Windows.Forms.Control)(object)this.txtCliente).Visible = false;
		this.labelCliente.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.labelCliente.AutoSize = true;
		this.labelCliente.Location = new System.Drawing.Point(473, 15);
		this.labelCliente.Name = "labelCliente";
		this.labelCliente.Size = new System.Drawing.Size(39, 13);
		this.labelCliente.TabIndex = 39;
		this.labelCliente.Text = "Cliente";
		this.labelCliente.Visible = false;
		((System.Windows.Forms.Control)(object)this.txtEntragado).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		((System.Windows.Forms.Control)(object)this.txtEntragado).Location = new System.Drawing.Point(518, 40);
		((System.Windows.Forms.Control)(object)this.txtEntragado).Name = "txtEntragado";
		((RepositoryItemButtonEdit)this.txtEntragado.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemTextEdit)this.txtEntragado.Properties).MaxLength = 50;
		((System.Windows.Forms.Control)(object)this.txtEntragado).Size = new System.Drawing.Size(212, 20);
		((System.Windows.Forms.Control)(object)this.txtEntragado).TabIndex = 42;
		((System.Windows.Forms.Control)(object)this.txtEntragado).Visible = false;
		this.labelEntragado.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.labelEntragado.AutoSize = true;
		this.labelEntragado.Location = new System.Drawing.Point(447, 43);
		this.labelEntragado.Name = "labelEntragado";
		this.labelEntragado.Size = new System.Drawing.Size(65, 13);
		this.labelEntragado.TabIndex = 41;
		this.labelEntragado.Text = "Entregada a";
		this.labelEntragado.Visible = false;
		this.dxErrorProvider1.ContainerControl = this;
		this.label4.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(418, 597);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(66, 13);
		this.label4.TabIndex = 44;
		this.label4.Text = "Salario Total";
		((System.Windows.Forms.Control)(object)this.txtSalarioTotal).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val4 = this.txtSalarioTotal;
		bits = new int[4];
		((BaseEdit)val4).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtSalarioTotal).Location = new System.Drawing.Point(490, 592);
		((System.Windows.Forms.Control)(object)this.txtSalarioTotal).Name = "txtSalarioTotal";
		((RepositoryItem)this.txtSalarioTotal.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtSalarioTotal.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtSalarioTotal.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtSalarioTotal.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtSalarioTotal.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtSalarioTotal.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtSalarioTotal.Properties.Mask.EditMask = "c";
		this.txtSalarioTotal.Properties.Mask.MaskType = (MaskType)3;
		this.txtSalarioTotal.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtSalarioTotal.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtSalarioTotal).Size = new System.Drawing.Size(109, 22);
		((System.Windows.Forms.Control)(object)this.txtSalarioTotal).TabIndex = 43;
		((BaseEdit)this.txtSalarioTotal).TabStop = false;
		this.openFileDialog1.Filter = "Venta|Venta*.zip";
		this.openFileDialog1.Title = "Selecione el fichero de Venta que desee importar";
		this.label8.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.label8.AutoSize = true;
		this.label8.Location = new System.Drawing.Point(639, 597);
		this.label8.Name = "label8";
		this.label8.Size = new System.Drawing.Size(68, 13);
		this.label8.TabIndex = 104;
		this.label8.Text = "Extracciones";
		((System.Windows.Forms.Control)(object)this.txtExtracciones).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		TextEdit val5 = this.txtExtracciones;
		bits = new int[4];
		((BaseEdit)val5).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtExtracciones).Location = new System.Drawing.Point(713, 592);
		((System.Windows.Forms.Control)(object)this.txtExtracciones).Name = "txtExtracciones";
		((RepositoryItem)this.txtExtracciones.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtExtracciones.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtExtracciones.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtExtracciones.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtExtracciones.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtExtracciones.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtExtracciones.Properties.Mask.EditMask = "c";
		this.txtExtracciones.Properties.Mask.MaskType = (MaskType)3;
		this.txtExtracciones.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtExtracciones.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtExtracciones).Size = new System.Drawing.Size(109, 22);
		((System.Windows.Forms.Control)(object)this.txtExtracciones).TabIndex = 103;
		((BaseEdit)this.txtExtracciones).TabStop = false;
		((System.Windows.Forms.Control)(object)this.txtTOTAL).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val6 = this.txtTOTAL;
		bits = new int[4];
		((BaseEdit)val6).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTOTAL).Location = new System.Drawing.Point(829, 592);
		((System.Windows.Forms.Control)(object)this.txtTOTAL).Name = "txtTOTAL";
		((RepositoryItem)this.txtTOTAL.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtTOTAL.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtTOTAL.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtTOTAL.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTOTAL.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTOTAL.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtTOTAL.Properties.Mask.EditMask = "c";
		this.txtTOTAL.Properties.Mask.MaskType = (MaskType)3;
		this.txtTOTAL.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtTOTAL.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtTOTAL).Size = new System.Drawing.Size(109, 22);
		((System.Windows.Forms.Control)(object)this.txtTOTAL).TabIndex = 105;
		((BaseEdit)this.txtTOTAL).TabStop = false;
		this.label9.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label9.AutoSize = true;
		this.label9.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.label9.Location = new System.Drawing.Point(864, 569);
		this.label9.Name = "label9";
		this.label9.Size = new System.Drawing.Size(47, 13);
		this.label9.TabIndex = 106;
		this.label9.Text = "TOTAL";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add(this.label9);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTOTAL);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtExtracciones);
		base.Controls.Add(this.label8);
		base.Controls.Add(this.label4);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtSalarioTotal);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtEntragado);
		base.Controls.Add(this.labelEntragado);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCliente);
		base.Controls.Add(this.labelCliente);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditConsignacion);
		base.Controls.Add(this.label6);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTotalTransferencia);
		base.Controls.Add(this.label5);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTotalEfectivo);
		base.Controls.Add(this.tabControl1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditInventariada);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add(this.bHalarVenta);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtImporteTotal);
		base.Controls.Add(this.panel1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.txtNo);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Ventas_Nueva";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Ventas - Nueva";
		base.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.Ventas_Nueva_FormClosing);
		base.Load += new System.EventHandler(this.Ventas_Nueva_Load);
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		this.panel1.ResumeLayout(false);
		this.panel1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtCajero.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).EndInit();
		this.tabControl1.ResumeLayout(false);
		this.tabPage1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).EndInit();
		this.tabPage3.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.dataGridView2).EndInit();
		this.contextMenuStrip2.ResumeLayout(false);
		this.tabPage2.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtTotalTransferencia.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtTotalEfectivo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditConsignacion.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCliente.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtEntragado.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtSalarioTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtExtracciones.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtTOTAL.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
