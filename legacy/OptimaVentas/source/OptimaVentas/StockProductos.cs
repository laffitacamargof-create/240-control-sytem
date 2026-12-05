using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using DevExpress.XtraPrinting;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class StockProductos : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem imprimirToolStripMenuItem;

	public StockProductos()
	{
		InitializeComponent();
	}

	private void OtrosGastos_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarDatos();
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["StockMin"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["StockMin"].DisplayFormat.FormatString = "n4";
		((ColumnView)gridView1).Columns["Saldo"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Saldo"].DisplayFormat.FormatString = "n4";
		gridView1.BestFitColumns();
	}

	private void CargarDatos()
	{
		Ado1.SelecionSQL = "SELECT * FROM StockProductos ORDER BY Codigo";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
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

	private void gridView1_RowCellStyle(object sender, RowCellStyleEventArgs e)
	{
		if (((CustomRowCellEventArgs)e).RowHandle >= 0 && Convert.ToDecimal(((ColumnView)gridView1).GetRowCellValue(((CustomRowCellEventArgs)e).RowHandle, ((ColumnView)gridView1).Columns["Saldo"])) < Convert.ToDecimal(((ColumnView)gridView1).GetRowCellValue(((CustomRowCellEventArgs)e).RowHandle, ((ColumnView)gridView1).Columns["StockMin"])))
		{
			e.Appearance.BackColor = Color.LightPink;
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
		//IL_0044: Unknown result type (might be due to invalid IL or missing references)
		//IL_004e: Expected Obj, but got Unknown
		//IL_022c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0236: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.StockProductos));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 701);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 1;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[1] { this.imprimirToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(162, 26);
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(161, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir Listado";
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		this.gridView1.RowCellStyle += new RowCellStyleEventHandler(this.gridView1_RowCellStyle);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "StockProductos";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Stock de Productos";
		base.Load += new System.EventHandler(this.OtrosGastos_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
	}
}
