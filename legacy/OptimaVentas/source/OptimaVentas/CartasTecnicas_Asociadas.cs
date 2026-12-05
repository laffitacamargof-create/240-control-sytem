using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class CartasTecnicas_Asociadas : Form
{
	private int IdCartaTecnica;

	private AdoFacil Ado1 = new AdoFacil();

	private bool Nuevo = false;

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

	private TextEdit txtCodigo;

	private Button bGuardar;

	public CartasTecnicas_Asociadas(int IdCartaTecnicaP)
	{
		InitializeComponent();
		IdCartaTecnica = IdCartaTecnicaP;
	}

	private void Productos_Asociados_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarDatos();
	}

	private void CargarDatos()
	{
		Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas_Asociadas WHERE IdCartaTecnica=" + IdCartaTecnica + " ORDER BY Codigo";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["IdCartaTecnica"].VisibleIndex = -1;
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		groupBox1.Text = "Nuevo Código";
		groupBox1.Visible = true;
		((Control)(object)gridControl1).Enabled = false;
		((Control)(object)txtCodigo).Focus();
		Nuevo = true;
	}

	private void modificarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			groupBox1.Text = "Modificar Código";
			groupBox1.Visible = true;
			((Control)(object)gridControl1).Enabled = false;
			((Control)(object)txtCodigo).Text = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]).ToString();
			((Control)(object)txtCodigo).Focus();
			Nuevo = false;
		}
	}

	private void eliminarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0 && MessageBox.Show("¿ Está seguro que desea eliminar este Código: ?\n\n" + ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]).ToString(), "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
		{
			string text = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]).ToString();
			Ado1.SelecionSQL = "DELETE FROM CartasTecnicas_Asociadas WHERE Codigo='" + text + "'";
			Ado1.Inicializar_NoKey();
			CargarDatos();
		}
	}

	private void bGuardar_Click(object sender, EventArgs e)
	{
		if (((Control)(object)txtCodigo).Text.Trim() != "")
		{
			if (Nuevo)
			{
				Ado1.SelecionSQL = "SELECT IdCartaTecnica FROM CartasTecnicas_Asociadas WHERE Codigo='" + ((Control)(object)txtCodigo).Text + "'";
				Ado1.Inicializar_NoKey();
				if (Ado1.CantRegistro > 0)
				{
					MessageBox.Show("Este Código ya está asociado a este u otra Carta Técnica", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
					return;
				}
				Ado1.SelecionSQL = "SELECT IdCartaTecnica FROM CartasTecnicas WHERE Codigo='" + ((Control)(object)txtCodigo).Text + "'";
				Ado1.Inicializar_NoKey();
				if (Ado1.CantRegistro > 0)
				{
					MessageBox.Show("Este Código ya lo usó en otra Carta Técnica", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
					return;
				}
			}
			else
			{
				string text = ((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Codigo"]).ToString();
				Ado1.SelecionSQL = "SELECT IdCartaTecnica FROM CartasTecnicas_Asociadas WHERE Codigo<>'" + text + "' AND Codigo='" + ((Control)(object)txtCodigo).Text + "'";
				Ado1.Inicializar_NoKey();
				if (Ado1.CantRegistro > 0)
				{
					MessageBox.Show("Este Código ya está asociado a este u otra Carta Técnica", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
					return;
				}
				Ado1.SelecionSQL = "DELETE FROM CartasTecnicas_Asociadas WHERE Codigo='" + text + "'";
				Ado1.Inicializar_NoKey();
			}
			Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas_Asociadas WHERE Codigo='" + ((Control)(object)txtCodigo).Text + "'";
			Ado1.Inicializar_NoKey();
			Ado1.Nuevo();
			Ado1.Registro("IdCartaTecnica", IdCartaTecnica.ToString());
			Ado1.Registro("Codigo", ((Control)(object)txtCodigo).Text.Trim());
			Ado1.Salvar();
			((Control)(object)txtCodigo).Text = "";
			CargarDatos();
		}
		groupBox1.Visible = false;
		((Control)(object)gridControl1).Enabled = true;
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
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.CartasTecnicas_Asociadas));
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
		this.txtCodigo = new TextEdit();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtCodigo.Properties).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(345, 280);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 2;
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
		this.gridView1.OptionsView.ShowGroupPanel = false;
		this.labelNombre.AutoSize = true;
		this.labelNombre.Location = new System.Drawing.Point(22, 23);
		this.labelNombre.Name = "labelNombre";
		this.labelNombre.Size = new System.Drawing.Size(40, 13);
		this.labelNombre.TabIndex = 4;
		this.labelNombre.Text = "Código";
		this.groupBox1.Controls.Add(this.bGuardar);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtCodigo);
		this.groupBox1.Controls.Add(this.labelNombre);
		this.groupBox1.Location = new System.Drawing.Point(66, 81);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(213, 118);
		this.groupBox1.TabIndex = 5;
		this.groupBox1.TabStop = false;
		this.groupBox1.Text = "Nuevo Código";
		this.groupBox1.Visible = false;
		this.bGuardar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bGuardar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bGuardar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bGuardar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bGuardar.Location = new System.Drawing.Point(108, 65);
		this.bGuardar.Name = "bGuardar";
		this.bGuardar.Size = new System.Drawing.Size(85, 28);
		this.bGuardar.TabIndex = 6;
		this.bGuardar.TabStop = false;
		this.bGuardar.Text = "Guardar";
		this.bGuardar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bGuardar.UseVisualStyleBackColor = true;
		this.bGuardar.Click += new System.EventHandler(this.bGuardar_Click);
		((System.Windows.Forms.Control)(object)this.txtCodigo).Location = new System.Drawing.Point(25, 39);
		((System.Windows.Forms.Control)(object)this.txtCodigo).Name = "txtCodigo";
		this.txtCodigo.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtCodigo.Properties.Mask.EditMask = "999999";
		this.txtCodigo.Properties.Mask.MaskType = (MaskType)6;
		((System.Windows.Forms.Control)(object)this.txtCodigo).Size = new System.Drawing.Size(168, 20);
		((System.Windows.Forms.Control)(object)this.txtCodigo).TabIndex = 5;
		base.AcceptButton = this.bGuardar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(345, 280);
		base.Controls.Add(this.groupBox1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "CartasTecnicas_Asociadas";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Código Asociados";
		base.Load += new System.EventHandler(this.Productos_Asociados_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtCodigo.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
