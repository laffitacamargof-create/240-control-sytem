using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Repository;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Columns;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;

namespace OptimaVentas;

public class BuscarCodigo : Form
{
	private bool xCodigo = true;

	private string Letra;

	private AdoFacil Ado1 = new AdoFacil();

	private bool Salir = false;

	private IContainer components = null;

	private Label label2;

	private GridControl gridControl1;

	private GridView gridView1;

	public TextEdit txtProducto;

	public BuscarCodigo(bool xCodigoP, string LetraP)
	{
		InitializeComponent();
		xCodigo = xCodigoP;
		Letra = LetraP;
	}

	private void BuscarCodigo_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT CartasTecnicas.Codigo, CartasTecnicas.Nombre, CartasTecnicas.PVenta\r\n                                FROM Familias INNER JOIN CartasTecnicas ON Familias.IdFamilia = CartasTecnicas.Familia\r\n                                WHERE (((CartasTecnicas.Activa)=True))\r\n                                ORDER BY CartasTecnicas.Codigo;";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Nombre"].OptionsFilter.AutoFilterCondition = (AutoFilterCondition)3;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatString = "c";
		gridView1.BestFitColumns();
	}

	private void BuscarCodigo_Paint(object sender, PaintEventArgs e)
	{
		if (Letra != "" && ((Control)(object)txtProducto).Text == "")
		{
			SendKeys.Send(Letra);
		}
	}

	private void txtProducto_EditValueChanged(object sender, EventArgs e)
	{
		//IL_003b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0045: Expected Obj, but got Unknown
		if (!Salir)
		{
			((ColumnView)gridView1).Columns["Nombre"].FilterInfo = new ColumnFilterInfo("Nombre LIKE '%" + ((Control)(object)txtProducto).Text + "%'");
		}
	}

	private void BuscarCodigo_KeyDown(object sender, KeyEventArgs e)
	{
		if (e.KeyCode == Keys.Escape)
		{
			Close();
		}
		if (e.KeyCode == Keys.Down)
		{
			((Control)(object)gridControl1).Focus();
		}
		if (e.KeyCode == Keys.Return && ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]) != DBNull.Value && ((BaseView)gridView1).RowCount > 0)
		{
			Salir = true;
			((BaseEdit)txtProducto).EditValue = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]).ToString();
			DialogResult = DialogResult.OK;
		}
	}

	private void gridControl1_DoubleClick(object sender, EventArgs e)
	{
		if (((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]) != DBNull.Value && ((BaseView)gridView1).RowCount > 0)
		{
			Salir = true;
			((BaseEdit)txtProducto).EditValue = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]).ToString();
			DialogResult = DialogResult.OK;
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
		//IL_0028: Unknown result type (might be due to invalid IL or missing references)
		//IL_0032: Expected Obj, but got Unknown
		//IL_0033: Unknown result type (might be due to invalid IL or missing references)
		//IL_003d: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.BuscarCodigo));
		this.label2 = new System.Windows.Forms.Label();
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		this.txtProducto = new TextEdit();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).BeginInit();
		base.SuspendLayout();
		this.label2.AutoSize = true;
		this.label2.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label2.Location = new System.Drawing.Point(12, 9);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(86, 24);
		this.label2.TabIndex = 51;
		this.label2.Text = "Producto";
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(12, 80);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(798, 399);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 1;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		((System.Windows.Forms.Control)(object)this.gridControl1).DoubleClick += new System.EventHandler(this.gridControl1_DoubleClick);
		this.gridView1.Appearance.Row.Font = new System.Drawing.Font("Tahoma", 14.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.gridView1.Appearance.Row.Options.UseFont = true;
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		((ColumnViewOptionsView)this.gridView1.OptionsView).ShowFilterPanelMode = (ShowFilterPanelMode)2;
		this.gridView1.OptionsView.ShowGroupPanel = false;
		((System.Windows.Forms.Control)(object)this.txtProducto).Location = new System.Drawing.Point(12, 45);
		((System.Windows.Forms.Control)(object)this.txtProducto).Name = "txtProducto";
		((RepositoryItem)this.txtProducto.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f);
		((RepositoryItem)this.txtProducto.Properties).Appearance.Options.UseFont = true;
		this.txtProducto.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtProducto).Size = new System.Drawing.Size(798, 29);
		((System.Windows.Forms.Control)(object)this.txtProducto).TabIndex = 0;
		((BaseEdit)this.txtProducto).EditValueChanged += new System.EventHandler(this.txtProducto_EditValueChanged);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(822, 491);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtProducto);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Controls.Add(this.label2);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.KeyPreview = true;
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "BuscarCodigo";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Buscar";
		base.Load += new System.EventHandler(this.BuscarCodigo_Load);
		base.Paint += new System.Windows.Forms.PaintEventHandler(this.BuscarCodigo_Paint);
		base.KeyDown += new System.Windows.Forms.KeyEventHandler(this.BuscarCodigo_KeyDown);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
