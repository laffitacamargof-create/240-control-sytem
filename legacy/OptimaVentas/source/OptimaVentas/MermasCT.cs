using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;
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

public class MermasCT : Form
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

	public MermasCT()
	{
		InitializeComponent();
	}

	private void MermasCT_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		((BaseEdit)txtAño).EditValue = DateTime.Today.Year;
	}

	private void txtAño_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void CargarDatos()
	{
		Ado1.SelecionSQL = "SELECT * FROM ConsultaMermasCT WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " ORDER BY [No]";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Inventariada"].Width = 50;
		((ColumnView)gridView1).Columns["No"].BestFit();
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		MermasCT_Nueva mermasCT_Nueva = new MermasCT_Nueva(0);
		if (mermasCT_Nueva.ShowDialog() == DialogResult.OK)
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
			int idMermaCTP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			MermasCT_Nueva mermasCT_Nueva = new MermasCT_Nueva(idMermaCTP);
			if (mermasCT_Nueva.ShowDialog() == DialogResult.OK)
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
			if (MessageBox.Show("¿ Está seguro que desea eliminar esta Merma de Carta Técnica?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
			{
				Ado1.SelecionSQL = "DELETE FROM MermasCT WHERE IdMermaCT=" + num;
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
		//IL_007b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0085: Expected Obj, but got Unknown
		//IL_0086: Unknown result type (might be due to invalid IL or missing references)
		//IL_0090: Expected Obj, but got Unknown
		//IL_04b2: Unknown result type (might be due to invalid IL or missing references)
		//IL_04b8: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.MermasCT));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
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
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[6] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem1, this.imprimirToolStripMenuItem, this.toolStripMenuItem2, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(162, 104);
		this.contextMenuStrip1.Opening += new System.ComponentModel.CancelEventHandler(this.contextMenuStrip1_Opening);
		this.nuevoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevoToolStripMenuItem.Name = "nuevoToolStripMenuItem";
		this.nuevoToolStripMenuItem.Size = new System.Drawing.Size(161, 22);
		this.nuevoToolStripMenuItem.Text = "Nueva";
		this.nuevoToolStripMenuItem.Click += new System.EventHandler(this.nuevoToolStripMenuItem_Click);
		this.modificarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.EditTableHS;
		this.modificarToolStripMenuItem.Name = "modificarToolStripMenuItem";
		this.modificarToolStripMenuItem.Size = new System.Drawing.Size(161, 22);
		this.modificarToolStripMenuItem.Text = "Modificar";
		this.modificarToolStripMenuItem.Click += new System.EventHandler(this.modificarToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(158, 6);
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(161, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir Listado";
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		this.toolStripMenuItem2.Name = "toolStripMenuItem2";
		this.toolStripMenuItem2.Size = new System.Drawing.Size(158, 6);
		this.eliminarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.eliminarToolStripMenuItem.Name = "eliminarToolStripMenuItem";
		this.eliminarToolStripMenuItem.Size = new System.Drawing.Size(161, 22);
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
		base.Name = "MermasCT";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Mermas de Cartas Técnicas";
		base.Load += new System.EventHandler(this.MermasCT_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtAño.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
