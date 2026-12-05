using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;
using DevExpress.Data;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using DevExpress.XtraPrinting;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class OtrosGastos : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem nuevoToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem1;

	private ToolStripMenuItem eliminarToolStripMenuItem;

	private ToolStripMenuItem modificarToolStripMenuItem;

	private ToolStripMenuItem imprimirToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem2;

	private SpinEdit txtAño;

	private Label label1;

	private ToolStripSeparator toolStripMenuItem3;

	private ToolStripMenuItem gastosAutomáticosToolStripMenuItem;

	public OtrosGastos()
	{
		InitializeComponent();
	}

	private void OtrosGastos_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		((BaseEdit)txtAño).EditValue = DateTime.Today.Year;
		((ColumnView)gridView1).Columns["Monto"].Summary.Add((SummaryItemType)0, "Monto", "{0:c}");
	}

	private void txtAño_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void CargarDatos()
	{
		Ado1.SelecionSQL = "SELECT * FROM ConsultaGastos WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " ORDER BY [No]";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Monto"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Monto"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["No"].BestFit();
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		OtrosGastos_Nuevo otrosGastos_Nuevo = new OtrosGastos_Nuevo(0);
		if (otrosGastos_Nuevo.ShowDialog() == DialogResult.OK)
		{
			CargarDatos();
			((ColumnView)gridView1).FocusedRowHandle = ((BaseView)gridView1).RowCount - 1;
		}
	}

	private void modificarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			int focusedRowHandle = ((ColumnView)gridView1).FocusedRowHandle;
			int idGastosP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			OtrosGastos_Nuevo otrosGastos_Nuevo = new OtrosGastos_Nuevo(idGastosP);
			if (otrosGastos_Nuevo.ShowDialog() == DialogResult.OK)
			{
				CargarDatos();
				((ColumnView)gridView1).FocusedRowHandle = focusedRowHandle;
			}
		}
	}

	private void eliminarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			int num = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			if (MessageBox.Show("¿ Está seguro que desea eliminar este Gasto ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
			{
				Ado1.SelecionSQL = "DELETE FROM OtrosGastos WHERE IdGastos=" + num;
				Ado1.Inicializar();
				CargarDatos();
			}
		}
	}

	private void imprimirToolStripMenuItem_Click(object sender, EventArgs e)
	{
		//IL_0019: Unknown result type (might be due to invalid IL or missing references)
		//IL_001f: Expected Obj, but got Unknown
		if (Ado1.CantRegistro > 0)
		{
			XlsExportOptions val = new XlsExportOptions((TextExportMode)0, true);
			gridControl1.ExportToXls(Application.StartupPath + "\\" + Text + ".xls", val);
			Thread.Sleep(500);
			Process.Start(Application.StartupPath + "\\" + Text + ".xls");
		}
	}

	private void gastosAutomáticosToolStripMenuItem_Click(object sender, EventArgs e)
	{
		OtrosGastos_Config otrosGastos_Config = new OtrosGastos_Config();
		if (otrosGastos_Config.ShowDialog() == DialogResult.OK)
		{
			GenerarGastosAutomaticos();
			CargarDatos();
		}
	}

	private void GenerarGastosAutomaticos()
	{
		AdoFacil adoFacil = new AdoFacil();
		adoFacil.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		adoFacil.SelecionSQL = "SELECT * FROM ConfigGastosAuto WHERE Activo=True";
		adoFacil.Inicializar();
		if (adoFacil.CantRegistro <= 0)
		{
			return;
		}
		DateTime dateTime = Convert.ToDateTime(adoFacil.Registro("FechaInicial"));
		int razon = Convert.ToInt32(adoFacil.Registro("IdRazon"));
		decimal monto = Convert.ToDecimal(adoFacil.Registro("Monto"));
		bool flag = Convert.ToBoolean(adoFacil.Registro("Lunes"));
		bool flag2 = Convert.ToBoolean(adoFacil.Registro("Martes"));
		bool flag3 = Convert.ToBoolean(adoFacil.Registro("Miercoles"));
		bool flag4 = Convert.ToBoolean(adoFacil.Registro("Jueves"));
		bool flag5 = Convert.ToBoolean(adoFacil.Registro("Viernes"));
		bool flag6 = Convert.ToBoolean(adoFacil.Registro("Sabado"));
		bool flag7 = Convert.ToBoolean(adoFacil.Registro("Domingo"));
		Ado1.SelecionSQL = "SELECT TOP 1 * FROM OtrosGastos WHERE Auto=True ORDER BY Fecha DESC";
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			dateTime = Convert.ToDateTime(Ado1.Registro("Fecha")).AddDays(1.0);
		}
		bool flag8 = false;
		DateTime dateTime2 = dateTime;
		while (dateTime2 <= DateTime.Today)
		{
			flag8 = true;
			switch (dateTime2.DayOfWeek)
			{
			case DayOfWeek.Monday:
				if (flag)
				{
					CrearGasto(dateTime2, razon, monto);
				}
				break;
			case DayOfWeek.Tuesday:
				if (flag2)
				{
					CrearGasto(dateTime2, razon, monto);
				}
				break;
			case DayOfWeek.Wednesday:
				if (flag3)
				{
					CrearGasto(dateTime2, razon, monto);
				}
				break;
			case DayOfWeek.Thursday:
				if (flag4)
				{
					CrearGasto(dateTime2, razon, monto);
				}
				break;
			case DayOfWeek.Friday:
				if (flag5)
				{
					CrearGasto(dateTime2, razon, monto);
				}
				break;
			case DayOfWeek.Saturday:
				if (flag6)
				{
					CrearGasto(dateTime2, razon, monto);
				}
				break;
			case DayOfWeek.Sunday:
				if (flag7)
				{
					CrearGasto(dateTime2, razon, monto);
				}
				break;
			}
			dateTime2 = dateTime2.AddDays(1.0);
		}
		if (flag8)
		{
			Ado1.ActualizarCambios();
		}
	}

	private void CrearGasto(DateTime Fecha, int Razon, decimal Monto)
	{
		Ado1.Nuevo();
		Ado1.Registro("Fecha", Fecha.ToShortDateString());
		Ado1.Registro("Razon", Razon.ToString());
		Ado1.Registro("Monto", Monto.ToString());
		Ado1.Registro("Observaciones", "Gasto Automático Diario");
		Ado1.Registro("Auto", "True");
		Ado1.SalvarMemoria();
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
		//IL_0091: Unknown result type (might be due to invalid IL or missing references)
		//IL_009b: Expected Obj, but got Unknown
		//IL_009c: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a6: Expected Obj, but got Unknown
		//IL_056a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0570: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.OtrosGastos));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem3 = new System.Windows.Forms.ToolStripSeparator();
		this.gastosAutomáticosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem2 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.txtAño = new SpinEdit();
		this.label1 = new System.Windows.Forms.Label();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtAño.Properties).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 701);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 1;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[8] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem3, this.gastosAutomáticosToolStripMenuItem, this.toolStripMenuItem1, this.imprimirToolStripMenuItem, this.toolStripMenuItem2, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(181, 132);
		this.nuevoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevoToolStripMenuItem.Name = "nuevoToolStripMenuItem";
		this.nuevoToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.nuevoToolStripMenuItem.Text = "Nuevo";
		this.nuevoToolStripMenuItem.Click += new System.EventHandler(this.nuevoToolStripMenuItem_Click);
		this.modificarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.EditTableHS;
		this.modificarToolStripMenuItem.Name = "modificarToolStripMenuItem";
		this.modificarToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.modificarToolStripMenuItem.Text = "Modificar";
		this.modificarToolStripMenuItem.Click += new System.EventHandler(this.modificarToolStripMenuItem_Click);
		this.toolStripMenuItem3.Name = "toolStripMenuItem3";
		this.toolStripMenuItem3.Size = new System.Drawing.Size(177, 6);
		this.gastosAutomáticosToolStripMenuItem.Image = OptimaVentas.Properties.Resources.ProcessWindow_6545;
		this.gastosAutomáticosToolStripMenuItem.Name = "gastosAutomáticosToolStripMenuItem";
		this.gastosAutomáticosToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.gastosAutomáticosToolStripMenuItem.Text = "Gastos Automáticos";
		this.gastosAutomáticosToolStripMenuItem.Visible = false;
		this.gastosAutomáticosToolStripMenuItem.Click += new System.EventHandler(this.gastosAutomáticosToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(177, 6);
		this.toolStripMenuItem1.Visible = false;
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir Listado";
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		this.toolStripMenuItem2.Name = "toolStripMenuItem2";
		this.toolStripMenuItem2.Size = new System.Drawing.Size(177, 6);
		this.eliminarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.eliminarToolStripMenuItem.Name = "eliminarToolStripMenuItem";
		this.eliminarToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.eliminarToolStripMenuItem.Text = "Eliminar";
		this.eliminarToolStripMenuItem.Click += new System.EventHandler(this.eliminarToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		((System.Windows.Forms.Control)(object)this.txtAño).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((BaseEdit)this.txtAño).EditValue = new decimal(new int[4] { 2000, 0, 0, 0 });
		((System.Windows.Forms.Control)(object)this.txtAño).Location = new System.Drawing.Point(898, 8);
		((System.Windows.Forms.Control)(object)this.txtAño).Name = "txtAño";
		((RepositoryItemButtonEdit)this.txtAño.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		this.txtAño.Properties.IsFloatValue = false;
		((RepositoryItemTextEdit)this.txtAño.Properties).Mask.EditMask = "9999";
		((RepositoryItemTextEdit)this.txtAño.Properties).Mask.MaskType = (MaskType)6;
		((System.Windows.Forms.Control)(object)this.txtAño).Size = new System.Drawing.Size(74, 20);
		((System.Windows.Forms.Control)(object)this.txtAño).TabIndex = 7;
		((BaseEdit)this.txtAño).EditValueChanged += new System.EventHandler(this.txtAño_EditValueChanged);
		this.label1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.label1.AutoSize = true;
		this.label1.BackColor = System.Drawing.Color.Transparent;
		this.label1.Location = new System.Drawing.Point(866, 11);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(26, 13);
		this.label1.TabIndex = 6;
		this.label1.Text = "Año";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtAño);
		base.Controls.Add(this.label1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "OtrosGastos";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Otros Gastos";
		base.Load += new System.EventHandler(this.OtrosGastos_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtAño.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
