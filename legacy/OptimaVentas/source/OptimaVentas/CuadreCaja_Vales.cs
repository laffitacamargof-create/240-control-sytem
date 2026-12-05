using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Data;
using DevExpress.Utils;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;

namespace OptimaVentas;

public class CuadreCaja_Vales : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	public CuadreCaja_Vales()
	{
		InitializeComponent();
	}

	private void CuadreCaja_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT POS.IdVenta, CartasTecnicas.Codigo, CartasTecnicas.Nombre, POS_Detalle.PVenta, POS_Detalle.Cantidad, POS_Detalle.PVenta*POS_Detalle.Cantidad AS Importe\r\n                                FROM (POS INNER JOIN POS_Detalle ON POS.IdVenta = POS_Detalle.IdVenta) INNER JOIN CartasTecnicas ON POS_Detalle.Codigo = CartasTecnicas.Codigo\r\n                                ORDER BY POS.IdVenta;";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["IdVenta"].Caption = "Vale #";
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
		gridView1.GroupSummary.Add((SummaryItemType)0, "Importe", ((ColumnView)gridView1).Columns["Importe"], "{0:c}");
		((ColumnView)gridView1).Columns["IdVenta"].Group();
		gridView1.ExpandAllGroups();
		gridView1.BestFitColumns();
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
		//IL_0002: Unknown result type (might be due to invalid IL or missing references)
		//IL_000c: Expected Obj, but got Unknown
		//IL_000d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0017: Expected Obj, but got Unknown
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(784, 561);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 2;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.gridView1.Appearance.FocusedRow.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.Appearance.FocusedRow.Options.UseFont = true;
		this.gridView1.Appearance.FooterPanel.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.Appearance.FooterPanel.Options.UseFont = true;
		this.gridView1.Appearance.GroupFooter.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.Appearance.GroupFooter.Options.UseFont = true;
		this.gridView1.Appearance.GroupRow.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.Appearance.GroupRow.Options.UseFont = true;
		this.gridView1.Appearance.HeaderPanel.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.Appearance.HeaderPanel.Options.UseFont = true;
		this.gridView1.Appearance.Row.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.Appearance.Row.Options.UseFont = true;
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowFooter = true;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(784, 561);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.MinimizeBox = false;
		base.Name = "CuadreCaja_Vales";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Vales";
		base.Load += new System.EventHandler(this.CuadreCaja_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
	}
}
