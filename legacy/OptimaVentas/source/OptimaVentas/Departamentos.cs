using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Departamentos : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private int IdDepa = 0;

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem nuevoToolStripMenuItem;

	private ToolStripMenuItem modificarToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem1;

	private ToolStripMenuItem eliminarToolStripMenuItem;

	private Label labelNombre;

	private GroupBox groupBox1;

	private TextEdit txtNombre;

	private Button bGuardar;

	public Departamentos()
	{
		InitializeComponent();
	}

	private void Departamentos_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarDatos();
	}

	private void CargarDatos()
	{
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY Departamento";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Departamento"].Caption = "Nombre";
		((ColumnView)gridView1).Columns["IdDpto"].VisibleIndex = -1;
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		groupBox1.Text = "Nuevo Departamento";
		groupBox1.Visible = true;
		((Control)(object)gridControl1).Enabled = false;
		((Control)(object)txtNombre).Focus();
		IdDepa = 0;
	}

	private void modificarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			IdDepa = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["IdDpto"]);
			groupBox1.Text = "Modificar Departamento";
			groupBox1.Visible = true;
			((Control)(object)gridControl1).Enabled = false;
			((Control)(object)txtNombre).Text = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Departamento"]).ToString();
			((Control)(object)txtNombre).Focus();
		}
	}

	private void eliminarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0 && MessageBox.Show("¿ Está seguro que desea eliminar este Departamento: ?\n\n" + ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Departamento"]).ToString(), "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
		{
			Ado1.SelecionSQL = "SELECT IdVenta FROM Ventas WHERE Departamento=" + IdDepa;
			Ado1.Inicializar();
			if (Ado1.CantRegistro == 0)
			{
				Ado1.SelecionSQL = "DELETE FROM Departamentos WHERE IdDpto=" + IdDepa;
				Ado1.Inicializar();
				CargarDatos();
			}
			else
			{
				MessageBox.Show("el Departamento selecionado no se puede eliminar\nporque ya tiene movimientos", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
			}
		}
	}

	private void bGuardar_Click(object sender, EventArgs e)
	{
		if (((Control)(object)txtNombre).Text.Trim() != "")
		{
			Ado1.SelecionSQL = "SELECT * FROM Departamentos WHERE IdDpto=" + IdDepa;
			Ado1.Inicializar();
			if (IdDepa == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Departamento", ((Control)(object)txtNombre).Text.Trim());
			Ado1.Salvar();
			((Control)(object)txtNombre).Text = "";
			CargarDatos();
		}
		groupBox1.Visible = false;
		((Control)(object)gridControl1).Enabled = true;
	}

	private void contextMenuStrip1_Opening(object sender, CancelEventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			eliminarToolStripMenuItem.Enabled = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["IdDpto"]) > 2;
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
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Departamentos));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.labelNombre = new System.Windows.Forms.Label();
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.bGuardar = new System.Windows.Forms.Button();
		this.txtNombre = new TextEdit();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtNombre.Properties).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(486, 280);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 2;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[4] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem1, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(153, 98);
		this.contextMenuStrip1.Opening += new System.ComponentModel.CancelEventHandler(this.contextMenuStrip1_Opening);
		this.nuevoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevoToolStripMenuItem.Name = "nuevoToolStripMenuItem";
		this.nuevoToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.nuevoToolStripMenuItem.Text = "Nuevo";
		this.nuevoToolStripMenuItem.Visible = false;
		this.nuevoToolStripMenuItem.Click += new System.EventHandler(this.nuevoToolStripMenuItem_Click);
		this.modificarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.EditTableHS;
		this.modificarToolStripMenuItem.Name = "modificarToolStripMenuItem";
		this.modificarToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.modificarToolStripMenuItem.Text = "Modificar";
		this.modificarToolStripMenuItem.Click += new System.EventHandler(this.modificarToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(149, 6);
		this.toolStripMenuItem1.Visible = false;
		this.eliminarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.eliminarToolStripMenuItem.Name = "eliminarToolStripMenuItem";
		this.eliminarToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.eliminarToolStripMenuItem.Text = "Eliminar";
		this.eliminarToolStripMenuItem.Visible = false;
		this.eliminarToolStripMenuItem.Click += new System.EventHandler(this.eliminarToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowGroupPanel = false;
		this.labelNombre.AutoSize = true;
		this.labelNombre.Location = new System.Drawing.Point(22, 23);
		this.labelNombre.Name = "labelNombre";
		this.labelNombre.Size = new System.Drawing.Size(44, 13);
		this.labelNombre.TabIndex = 4;
		this.labelNombre.Text = "Nombre";
		this.groupBox1.Controls.Add(this.bGuardar);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtNombre);
		this.groupBox1.Controls.Add(this.labelNombre);
		this.groupBox1.Location = new System.Drawing.Point(75, 81);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(337, 118);
		this.groupBox1.TabIndex = 5;
		this.groupBox1.TabStop = false;
		this.groupBox1.Text = "Nuevo Departamento";
		this.groupBox1.Visible = false;
		this.bGuardar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bGuardar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bGuardar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bGuardar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bGuardar.Location = new System.Drawing.Point(232, 65);
		this.bGuardar.Name = "bGuardar";
		this.bGuardar.Size = new System.Drawing.Size(85, 28);
		this.bGuardar.TabIndex = 6;
		this.bGuardar.TabStop = false;
		this.bGuardar.Text = "Guardar";
		this.bGuardar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bGuardar.UseVisualStyleBackColor = true;
		this.bGuardar.Click += new System.EventHandler(this.bGuardar_Click);
		((System.Windows.Forms.Control)(object)this.txtNombre).Location = new System.Drawing.Point(25, 39);
		((System.Windows.Forms.Control)(object)this.txtNombre).Name = "txtNombre";
		this.txtNombre.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtNombre).Size = new System.Drawing.Size(292, 20);
		((System.Windows.Forms.Control)(object)this.txtNombre).TabIndex = 5;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(486, 280);
		base.Controls.Add(this.groupBox1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Departamentos";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Departamentos";
		base.Load += new System.EventHandler(this.Departamentos_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtNombre.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
