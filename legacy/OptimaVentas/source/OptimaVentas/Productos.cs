using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Productos : Form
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

	public Productos()
	{
		InitializeComponent();
	}

	private void Productos_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarDatos();
	}

	private void CargarDatos()
	{
		Ado1.SelecionSQL = "SELECT FORMAT(Productos.IdFamilia, '00') & ' - ' & Familias.Familia AS Familia, Productos.Codigo, Productos.Nombre, UM.UM, Productos.PCosto, Productos.StockMin, Productos.Activo\r\n                                FROM Familias INNER JOIN (UM INNER JOIN Productos ON UM.IdUM = Productos.UM) ON Familias.IdFamilia = Productos.IdFamilia\r\n                                ORDER BY Productos.Codigo;";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Nombre"].Caption = "Descripción";
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["StockMin"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["StockMin"].DisplayFormat.FormatString = "n4";
		((ColumnView)gridView1).Columns["Activo"].Width = 50;
		((ColumnView)gridView1).Columns["Familia"].Group();
		gridView1.ExpandAllGroups();
		gridView1.BestFitColumns();
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Productos_Nuevo productos_Nuevo = new Productos_Nuevo(0);
		if (productos_Nuevo.ShowDialog() == DialogResult.OK)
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
			int idProductoP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]);
			Productos_Nuevo productos_Nuevo = new Productos_Nuevo(idProductoP);
			if (productos_Nuevo.ShowDialog() == DialogResult.OK)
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
		int num = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]);
		string text = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Nombre"]).ToString();
		if (MessageBox.Show("¿ Está seguro que desea eliminar este producto: ?\n\n" + num + " - " + text, "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes)
		{
			return;
		}
		Ado1.SelecionSQL = "SELECT Codigo FROM Movimientos WHERE Codigo=" + num;
		Ado1.Inicializar();
		if (Ado1.CantRegistro == 0)
		{
			Ado1.SelecionSQL = "SELECT IdCartaTecnica FROM CartasTecnicas_Detalle WHERE Codigo=" + num;
			Ado1.Inicializar();
			if (Ado1.CantRegistro == 0)
			{
				Ado1.SelecionSQL = "DELETE FROM Productos WHERE Codigo=" + num;
				Ado1.Inicializar();
				CargarDatos();
			}
			else
			{
				MessageBox.Show("el Producto selecionado no se puede eliminar\nporque está en una Carta Técnica", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
			}
		}
		else
		{
			MessageBox.Show("el Producto selecionado no se puede eliminar\nporque ya tiene movimientos", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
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
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Productos));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.panel1 = new System.Windows.Forms.Panel();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(899, 576);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 0;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[4] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem1, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(126, 76);
		this.nuevoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevoToolStripMenuItem.Name = "nuevoToolStripMenuItem";
		this.nuevoToolStripMenuItem.Size = new System.Drawing.Size(125, 22);
		this.nuevoToolStripMenuItem.Text = "Nuevo";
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
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 576);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(899, 47);
		this.panel1.TabIndex = 1;
		this.panel1.Visible = false;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(899, 623);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Controls.Add(this.panel1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Productos";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Productos";
		base.Load += new System.EventHandler(this.Productos_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
	}
}
