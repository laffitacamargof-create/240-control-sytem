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
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class CartasTecnicas : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem nuevoToolStripMenuItem;

	private ToolStripMenuItem modificarToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem1;

	private ToolStripMenuItem eliminarToolStripMenuItem;

	private Panel panel1;

	private Button bAceptar;

	private Label label1;

	private Label label2;

	private DateEdit txtFecha;

	private Label label3;

	public TextEdit txtPorciento;

	public CartasTecnicas()
	{
		InitializeComponent();
	}

	private void CartasTecnicas_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarDatos();
	}

	private void CargarDatos()
	{
		Ado1.SelecionSQL = "SELECT ConsultaCartaTecnica.IdDpto, ConsultaCartaTecnica.IdCartaTecnica, ConsultaCartaTecnica.IdFamilia, ConsultaCartaTecnica.Departamento, Format(ConsultaCartaTecnica.IdFamilia,'00') & ' - ' & ConsultaCartaTecnica.Familia AS Familia, ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre, ConsultaCartaTecnica.PCosto, ConsultaCartaTecnica.PVenta, ConsultaCartaTecnica.SalarioUnidad, ConsultaCartaTecnica.SalarioPorciento, ConsultaCartaTecnica.Activa\r\n                                FROM ConsultaCartaTecnica\r\n                                ORDER BY ConsultaCartaTecnica.Codigo;";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["IdDpto"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["IdCartaTecnica"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["IdFamilia"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["SalarioUnidad"].Caption = "Salario U";
		((ColumnView)gridView1).Columns["SalarioUnidad"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["SalarioUnidad"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["SalarioPorciento"].Caption = "Salario P";
		((ColumnView)gridView1).Columns["SalarioPorciento"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["SalarioPorciento"].DisplayFormat.FormatString = "{0:##.####\\%}";
		((ColumnView)gridView1).Columns["Activa"].Width = 50;
		((ColumnView)gridView1).Columns["Departamento"].Group();
		((ColumnView)gridView1).Columns["Familia"].Group();
		gridView1.ExpandAllGroups();
		gridView1.BestFitColumns();
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		CartasTecnicas_Nueva cartasTecnicas_Nueva = new CartasTecnicas_Nueva(0);
		if (cartasTecnicas_Nueva.ShowDialog() == DialogResult.OK)
		{
			CargarDatos();
			((ColumnView)gridView1).FocusedRowHandle = ((BaseView)gridView1).RowCount - 1;
		}
	}

	private void modificarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			int idCTP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["IdCartaTecnica"]);
			int focusedRowHandle = ((ColumnView)gridView1).FocusedRowHandle;
			CartasTecnicas_Nueva cartasTecnicas_Nueva = new CartasTecnicas_Nueva(idCTP);
			if (cartasTecnicas_Nueva.ShowDialog() == DialogResult.OK)
			{
				CargarDatos();
				((ColumnView)gridView1).FocusedRowHandle = focusedRowHandle;
			}
		}
	}

	private void eliminarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) || gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) || ((BaseView)gridView1).RowCount <= 0)
		{
			return;
		}
		int num = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["IdCartaTecnica"]);
		string text = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Nombre"]).ToString();
		if (MessageBox.Show("¿ Está seguro que desea eliminar esta Carta Técnica: ?\n\n" + num + " - " + text, "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
		{
			Ado1.SelecionSQL = "SELECT IdVenta FROM Ventas_Detalle WHERE IdCartaTecnica=" + num;
			Ado1.Inicializar();
			if (Ado1.CantRegistro == 0)
			{
				Ado1.SelecionSQL = "DELETE FROM CartasTecnicas WHERE IdCartaTecnica=" + num;
				Ado1.Inicializar();
				CargarDatos();
			}
			else
			{
				MessageBox.Show("la Carta Técnica selecionada no se puede eliminar\nporque ya tiene ventas", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
			}
		}
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		if (MessageBox.Show("¿ Está seguro que desea enviar todo el clasificador\na las Cajas Registradoras ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes)
		{
			return;
		}
		Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas WHERE Activa=True";
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			SeleccionarCajas seleccionarCajas = new SeleccionarCajas(0);
			seleccionarCajas.Text = "Seleccione las Cajas a las que desea Enviar";
			if (seleccionarCajas.ShowDialog() != DialogResult.OK)
			{
				return;
			}
			for (int i = 0; i < ((BaseListBoxControl)seleccionarCajas.checkCajas).ItemCount; i++)
			{
				if (((BaseCheckedListBoxControl)seleccionarCajas.checkCajas).GetItemCheckState(i) != CheckState.Checked)
				{
					continue;
				}
				Ado1.SelecionSQL = "SELECT * FROM RedCajas WHERE IdCaja=" + ((BaseListBoxControl)seleccionarCajas.checkCajas).GetItemValue(i);
				Ado1.Inicializar();
				string text = Ado1.Registro("No");
				string text2 = Ado1.Registro("IP");
				string text3 = Ado1.Registro("Tipo");
				if (text3 == "Optima")
				{
					Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas WHERE Activa=True";
					Ado1.Inicializar();
					StreamWriter streamWriter = new StreamWriter(Application.StartupPath + "\\plu.csv", append: false, Encoding.Default);
					for (int j = 0; j < Ado1.CantRegistro; j++)
					{
						string text4 = "0000000000000" + Ado1.Tabla.Rows[j]["Codigo"].ToString();
						text4 = text4.Substring(text4.Length - 13, 13);
						string text5 = Ado1.Tabla.Rows[j]["Familia"].ToString();
						string text6 = Ado1.Tabla.Rows[j]["Nombre"].ToString().ToUpper();
						if (text6.Length > 20)
						{
							text6 = text6.Substring(0, 20);
						}
						string text7 = Ado1.Tabla.Rows[j]["Printer"].ToString();
						string text8 = Convert.ToDecimal(Ado1.Tabla.Rows[j]["PVenta"]).ToString("n0");
						streamWriter.WriteLine("10000;" + text4 + ";\"" + text6 + "\";;" + text5 + ";;;" + text8 + ";;;;;;;;;;;;;;;;;;;;;0;;;;;;;;0;;999,999;1;;0;123456;;;" + text7 + ";");
					}
					streamWriter.Close();
					Ado1.SelecionSQL = "SELECT * FROM EnviaPlu ORDER BY Id";
					Ado1.Inicializar();
					streamWriter = new StreamWriter(Application.StartupPath + "\\gom.cmd", append: false, Encoding.Default);
					for (int j = 0; j < 11; j++)
					{
						switch (j)
						{
						case 5:
							streamWriter.WriteLine(Ado1.Tabla.Rows[j]["text"].ToString() + text2);
							break;
						case 7:
							streamWriter.WriteLine(Ado1.Tabla.Rows[j]["text"].ToString() + text);
							break;
						case 8:
							streamWriter.WriteLine(";" + Ado1.Tabla.Rows[j]["text"].ToString());
							break;
						case 9:
							streamWriter.WriteLine(Ado1.Tabla.Rows[j]["text"].ToString() + Application.StartupPath + "\\plu.csv");
							break;
						default:
							streamWriter.WriteLine(Ado1.Tabla.Rows[j]["text"].ToString());
							break;
						}
					}
					streamWriter.Close();
					Process.Start("qdriver.exe", "gom.cmd");
					int num = 1;
					while (num > 0)
					{
						Process[] processesByName = Process.GetProcessesByName("qdriver");
						num = processesByName.Length;
					}
					File.Delete(Application.StartupPath + "\\gom.cmd");
					File.Delete(Application.StartupPath + "\\plu.csv");
					continue;
				}
				AdoFacil adoFacil = new AdoFacil();
				adoFacil.MDBLocalizacion = text2 + "\\pos.cab";
				adoFacil.SelecionSQL = "SELECT * FROM Config";
				adoFacil.Inicializar();
				if (((BaseEdit)txtFecha).EditValue != null)
				{
					adoFacil.Registro("RebajaFecha", ((BaseEdit)txtFecha).EditValue.ToString());
					adoFacil.Registro("RebajaPorciento", ((BaseEdit)txtPorciento).EditValue.ToString());
				}
				else
				{
					adoFacil.Registro("RebajaFecha", "");
					adoFacil.Registro("RebajaPorciento", "0");
				}
				adoFacil.Salvar();
				Ado1.SelecionSQL = "SELECT * FROM Familias";
				Ado1.Inicializar();
				adoFacil.SelecionSQL = "DELETE FROM Familias";
				adoFacil.Inicializar();
				adoFacil.SelecionSQL = "SELECT * FROM Familias WHERE IdFamilia=0";
				adoFacil.Inicializar();
				for (int j = 0; j < Ado1.CantRegistro; j++)
				{
					adoFacil.Nuevo();
					adoFacil.Registro("IdFamilia", Ado1.Tabla.Rows[j]["IdFamilia"].ToString());
					adoFacil.Registro("Familia", Ado1.Tabla.Rows[j]["Familia"].ToString());
					adoFacil.SalvarMemoria();
				}
				adoFacil.ActualizarCambios();
				Ado1.SelecionSQL = "SELECT CartasTecnicas.IdCartaTecnica, CartasTecnicas.Codigo, CartasTecnicas.Nombre, CartasTecnicas.PVenta, CartasTecnicas.Familia, CartasTecnicas.Printer\r\n                                                        FROM Productos INNER JOIN (CartasTecnicas INNER JOIN CartasTecnicas_Detalle ON CartasTecnicas.IdCartaTecnica = CartasTecnicas_Detalle.IdCartaTecnica) ON Productos.Codigo = CartasTecnicas_Detalle.Codigo\r\n                                                        WHERE (((CartasTecnicas.Activa)=True))\r\n                                                        GROUP BY CartasTecnicas.IdCartaTecnica, CartasTecnicas.Codigo, CartasTecnicas.Nombre, CartasTecnicas.PVenta, CartasTecnicas.Familia, CartasTecnicas.Printer;";
				Ado1.Inicializar();
				if (Ado1.CantRegistro > 0)
				{
					adoFacil.SelecionSQL = "DELETE FROM Productos";
					adoFacil.Inicializar();
					adoFacil.SelecionSQL = "SELECT * FROM Productos WHERE Codigo=''";
					adoFacil.Inicializar();
					for (int j = 0; j < Ado1.CantRegistro; j++)
					{
						adoFacil.Nuevo();
						adoFacil.Registro("IdProducto", Ado1.Tabla.Rows[j]["IdCartaTecnica"].ToString());
						adoFacil.Registro("Codigo", Ado1.Tabla.Rows[j]["Codigo"].ToString());
						adoFacil.Registro("Familia", Ado1.Tabla.Rows[j]["Familia"].ToString());
						adoFacil.Registro("Nombre", Ado1.Tabla.Rows[j]["Nombre"].ToString());
						adoFacil.Registro("PVenta", Ado1.Tabla.Rows[j]["PVenta"].ToString());
						adoFacil.Registro("Activo", "True");
						adoFacil.SalvarMemoria();
					}
					adoFacil.ActualizarCambios();
				}
				Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas_Asociadas";
				Ado1.Inicializar();
				adoFacil.SelecionSQL = "DELETE FROM Productos_Asociados";
				adoFacil.Inicializar();
				adoFacil.SelecionSQL = "SELECT * FROM Productos_Asociados WHERE IdProducto=0";
				adoFacil.Inicializar();
				for (int j = 0; j < Ado1.CantRegistro; j++)
				{
					adoFacil.Nuevo();
					adoFacil.Registro("IdProducto", Ado1.Tabla.Rows[j]["IdCartaTecnica"].ToString());
					adoFacil.Registro("Codigo", Ado1.Tabla.Rows[j]["Codigo"].ToString());
					adoFacil.SalvarMemoria();
				}
				adoFacil.ActualizarCambios();
			}
			MessageBox.Show("Clasificador enviado correctamente", "Cajas", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
		}
		else
		{
			MessageBox.Show("No hay Productos activos para enviar", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
		}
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
		//IL_001d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0027: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		//IL_0091: Unknown result type (might be due to invalid IL or missing references)
		//IL_009b: Expected Obj, but got Unknown
		//IL_00a7: Unknown result type (might be due to invalid IL or missing references)
		//IL_00b1: Expected Obj, but got Unknown
		//IL_063f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0645: Expected Obj, but got Unknown
		//IL_066a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0670: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.CartasTecnicas));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label1 = new System.Windows.Forms.Label();
		this.txtFecha = new DateEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtPorciento = new TextEdit();
		this.label3 = new System.Windows.Forms.Label();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtPorciento.Properties).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 654);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 0;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[4] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem1, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(126, 76);
		this.nuevoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevoToolStripMenuItem.Name = "nuevoToolStripMenuItem";
		this.nuevoToolStripMenuItem.Size = new System.Drawing.Size(125, 22);
		this.nuevoToolStripMenuItem.Text = "Nueva";
		this.nuevoToolStripMenuItem.Click += new System.EventHandler(this.nuevoToolStripMenuItem_Click);
		this.modificarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.EditTableHS;
		this.modificarToolStripMenuItem.Name = "modificarToolStripMenuItem";
		this.modificarToolStripMenuItem.Size = new System.Drawing.Size(125, 22);
		this.modificarToolStripMenuItem.Text = "Modificar";
		this.modificarToolStripMenuItem.Click += new System.EventHandler(this.modificarToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(122, 6);
		this.eliminarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.eliminarToolStripMenuItem.Name = "eliminarToolStripMenuItem";
		this.eliminarToolStripMenuItem.Size = new System.Drawing.Size(125, 22);
		this.eliminarToolStripMenuItem.Text = "Eliminar";
		this.eliminarToolStripMenuItem.Click += new System.EventHandler(this.eliminarToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.label3);
		this.panel1.Controls.Add((System.Windows.Forms.Control)(object)this.txtPorciento);
		this.panel1.Controls.Add(this.label2);
		this.panel1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha);
		this.panel1.Controls.Add(this.label1);
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 654);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(984, 47);
		this.panel1.TabIndex = 1;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.caja;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(750, 10);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(222, 28);
		this.bAceptar.TabIndex = 1;
		this.bAceptar.Text = "Enviar Clasificador a las Cajas";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(12, 18);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(82, 13);
		this.label1.TabIndex = 2;
		this.label1.Text = "Aplicar rebaja el";
		((BaseEdit)this.txtFecha).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFecha).Location = new System.Drawing.Point(100, 15);
		((System.Windows.Forms.Control)(object)this.txtFecha).Name = "txtFecha";
		((RepositoryItemButtonEdit)this.txtFecha.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemButtonEdit)this.txtFecha.Properties.VistaTimeProperties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtFecha).Size = new System.Drawing.Size(103, 20);
		((System.Windows.Forms.Control)(object)this.txtFecha).TabIndex = 40;
		((BaseEdit)this.txtFecha).TabStop = false;
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(209, 18);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(21, 13);
		this.label2.TabIndex = 41;
		this.label2.Text = "del";
		((BaseEdit)this.txtPorciento).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtPorciento).Location = new System.Drawing.Point(236, 15);
		((System.Windows.Forms.Control)(object)this.txtPorciento).Name = "txtPorciento";
		((RepositoryItem)this.txtPorciento.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtPorciento.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtPorciento.Properties.Mask.EditMask = "n0";
		this.txtPorciento.Properties.Mask.MaskType = (MaskType)3;
		this.txtPorciento.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtPorciento).Size = new System.Drawing.Size(50, 20);
		((System.Windows.Forms.Control)(object)this.txtPorciento).TabIndex = 42;
		((BaseEdit)this.txtPorciento).TabStop = false;
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(292, 18);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(15, 13);
		this.label3.TabIndex = 43;
		this.label3.Text = "%";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Controls.Add(this.panel1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "CartasTecnicas";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Cartas Técnicas";
		base.Load += new System.EventHandler(this.CartasTecnicas_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		this.panel1.ResumeLayout(false);
		this.panel1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtPorciento.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
