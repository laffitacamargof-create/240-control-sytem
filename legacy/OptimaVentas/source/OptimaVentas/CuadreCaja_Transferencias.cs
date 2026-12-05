using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Data;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;

namespace OptimaVentas;

public class CuadreCaja_Transferencias : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private CheckEdit checkEditTodo;

	public CuadreCaja_Transferencias()
	{
		InitializeComponent();
	}

	private void CuadreCaja_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarDatos();
		((ColumnView)gridView1).Columns["IdVenta"].Caption = "Vale #";
		((ColumnView)gridView1).Columns["Fecha"].DisplayFormat.FormatType = (FormatType)2;
		((ColumnView)gridView1).Columns["Fecha"].DisplayFormat.FormatString = "dd/MM/yyyy hh:mm tt";
		((ColumnView)gridView1).Columns["TotalEfectivo"].Caption = "Efectivo";
		((ColumnView)gridView1).Columns["TotalEfectivo"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["TotalEfectivo"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["TotalTransferencia"].Caption = "Transferencia";
		((ColumnView)gridView1).Columns["TotalTransferencia"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["TotalTransferencia"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["TotalEfectivo"].Summary.Add((SummaryItemType)0, "TotalEfectivo", "{0:c}");
		((ColumnView)gridView1).Columns["TotalTransferencia"].Summary.Add((SummaryItemType)0, "TotalTransferencia", "{0:c}");
		gridView1.BestFitColumns();
	}

	private void checkEditTodo_CheckedChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void CargarDatos()
	{
		if (checkEditTodo.Checked)
		{
			Text = "Cuadre de Caja - Detalle Completo";
			Ado1.SelecionSQL = "SELECT IdVenta, Fecha, TotalEfectivo, TotalTransferencia FROM POS ORDER BY IdVenta";
		}
		else
		{
			Text = "Cuadre de Caja - Detalle solo Transferencias";
			Ado1.SelecionSQL = "SELECT IdVenta, Fecha, TotalEfectivo, TotalTransferencia FROM POS WHERE TotalTransferencia>0 ORDER BY IdVenta";
		}
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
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
		//IL_0018: Unknown result type (might be due to invalid IL or missing references)
		//IL_0022: Expected Obj, but got Unknown
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		this.checkEditTodo = new CheckEdit();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditTodo.Properties).BeginInit();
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
		((System.Windows.Forms.Control)(object)this.checkEditTodo).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditTodo).Location = new System.Drawing.Point(683, 8);
		((System.Windows.Forms.Control)(object)this.checkEditTodo).Name = "checkEditTodo";
		this.checkEditTodo.Properties.Caption = "Mostrar Todo";
		((System.Windows.Forms.Control)(object)this.checkEditTodo).Size = new System.Drawing.Size(91, 19);
		((System.Windows.Forms.Control)(object)this.checkEditTodo).TabIndex = 3;
		this.checkEditTodo.CheckedChanged += new System.EventHandler(this.checkEditTodo_CheckedChanged);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(784, 561);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditTodo);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.MinimizeBox = false;
		base.Name = "CuadreCaja_Transferencias";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Cuadre de Caja - Detalle solo Transferencias";
		base.Load += new System.EventHandler(this.CuadreCaja_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditTodo.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
