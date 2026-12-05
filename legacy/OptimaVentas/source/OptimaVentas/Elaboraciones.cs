using System;
using System.ComponentModel;
using System.Data;
using System.Drawing;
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

public class Elaboraciones : Form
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

	private SpinEdit txtAño;

	private Label label1;

	public LookUpEdit txtMes;

	private Label label2;

	public Elaboraciones()
	{
		InitializeComponent();
	}

	private void Elaboraciones_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		DataTable dataTable = new DataTable("Mes");
		dataTable.Columns.Add("IdMes");
		dataTable.Columns.Add("Mes");
		dataTable.Rows.Add("0", "( TODOS )");
		dataTable.Rows.Add("1", "ENERO");
		dataTable.Rows.Add("2", "FEBRERO");
		dataTable.Rows.Add("3", "MARZO");
		dataTable.Rows.Add("4", "ABRIL");
		dataTable.Rows.Add("5", "MAYO");
		dataTable.Rows.Add("6", "JUNIO");
		dataTable.Rows.Add("7", "JULIO");
		dataTable.Rows.Add("8", "AGOSTO");
		dataTable.Rows.Add("9", "SEPTIEMBRE");
		dataTable.Rows.Add("10", "OCTUBRE");
		dataTable.Rows.Add("11", "NOMVIEMBRE");
		dataTable.Rows.Add("12", "DICIEMBRE");
		((RepositoryItemLookUpEditBase)txtMes.Properties).DataSource = dataTable;
		((RepositoryItemLookUpEditBase)txtMes.Properties).DisplayMember = "Mes";
		((RepositoryItemLookUpEditBase)txtMes.Properties).ValueMember = "IdMes";
		((BaseEdit)txtMes).EditValue = DateTime.Today.Month.ToString();
		((BaseEdit)txtAño).EditValue = DateTime.Today.Year;
	}

	private void txtAño_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void txtMes_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void CargarDatos()
	{
		if (((BaseEdit)txtMes).EditValue != null)
		{
			if (((BaseEdit)txtMes).EditValue.ToString() == "0")
			{
				Ado1.SelecionSQL = "SELECT * FROM ConsultaElaboraciones WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " ORDER BY IdEH";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT * FROM ConsultaElaboraciones WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " AND Month(Fecha)=" + ((BaseEdit)txtMes).EditValue.ToString() + " ORDER BY IdEH";
			}
			Ado1.Inicializar();
			gridControl1.DataSource = Ado1.Tabla;
			((ColumnView)gridView1).Columns["IdEH"].Caption = "No";
			((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
			((ColumnView)gridView1).Columns["Inventariada"].Width = 50;
			((ColumnView)gridView1).Columns["IdEH"].BestFit();
		}
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Elaboraciones_Nueva elaboraciones_Nueva = new Elaboraciones_Nueva(0);
		if (elaboraciones_Nueva.ShowDialog() == DialogResult.OK)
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
			int idEHP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["IdEH"]);
			Elaboraciones_Nueva elaboraciones_Nueva = new Elaboraciones_Nueva(idEHP);
			if (elaboraciones_Nueva.ShowDialog() == DialogResult.OK)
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
			int num = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["IdEH"]);
			if (MessageBox.Show("¿ Está seguro que desea eliminar esta Elaboración ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
			{
				Ado1.SelecionSQL = "DELETE FROM Elaboraciones_Hechas WHERE IdEH=" + num;
				Ado1.Inicializar();
				CargarDatos();
			}
		}
	}

	private void contextMenuStrip1_Opening(object sender, CancelEventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			if (Convert.ToBoolean(((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Inventariada"])))
			{
				modificarToolStripMenuItem.Text = "Ver";
				eliminarToolStripMenuItem.Enabled = false;
			}
			else
			{
				modificarToolStripMenuItem.Text = "Modificar";
				eliminarToolStripMenuItem.Enabled = true;
			}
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
		//IL_0070: Unknown result type (might be due to invalid IL or missing references)
		//IL_007a: Expected Obj, but got Unknown
		//IL_0086: Unknown result type (might be due to invalid IL or missing references)
		//IL_0090: Expected Obj, but got Unknown
		//IL_0405: Unknown result type (might be due to invalid IL or missing references)
		//IL_040b: Expected Obj, but got Unknown
		//IL_055f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0565: Expected Obj, but got Unknown
		//IL_0592: Unknown result type (might be due to invalid IL or missing references)
		//IL_0598: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Elaboraciones));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.txtAño = new SpinEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtMes = new LookUpEdit();
		this.label2 = new System.Windows.Forms.Label();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtAño.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtMes.Properties).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 701);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 0;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[4] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem1, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(126, 76);
		this.contextMenuStrip1.Opening += new System.ComponentModel.CancelEventHandler(this.contextMenuStrip1_Opening);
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
		((System.Windows.Forms.Control)(object)this.txtAño).TabIndex = 9;
		((BaseEdit)this.txtAño).EditValueChanged += new System.EventHandler(this.txtAño_EditValueChanged);
		this.label1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.label1.AutoSize = true;
		this.label1.BackColor = System.Drawing.Color.Transparent;
		this.label1.Location = new System.Drawing.Point(866, 11);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(26, 13);
		this.label1.TabIndex = 8;
		this.label1.Text = "Año";
		((System.Windows.Forms.Control)(object)this.txtMes).Location = new System.Drawing.Point(734, 8);
		((System.Windows.Forms.Control)(object)this.txtMes).Name = "txtMes";
		((RepositoryItemButtonEdit)this.txtMes.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtMes.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Mes", "Mes")
		});
		((RepositoryItem)this.txtMes.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtMes.Properties).ShowFooter = false;
		this.txtMes.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtMes).Size = new System.Drawing.Size(126, 20);
		((System.Windows.Forms.Control)(object)this.txtMes).TabIndex = 13;
		((BaseEdit)this.txtMes).TabStop = false;
		((BaseEdit)this.txtMes).EditValueChanged += new System.EventHandler(this.txtMes_EditValueChanged);
		this.label2.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.label2.AutoSize = true;
		this.label2.BackColor = System.Drawing.Color.Transparent;
		this.label2.Location = new System.Drawing.Point(701, 11);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(27, 13);
		this.label2.TabIndex = 12;
		this.label2.Text = "Mes";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtMes);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtAño);
		base.Controls.Add(this.label1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Elaboraciones";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Elaboraciones";
		base.Load += new System.EventHandler(this.Elaboraciones_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtAño.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtMes.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
