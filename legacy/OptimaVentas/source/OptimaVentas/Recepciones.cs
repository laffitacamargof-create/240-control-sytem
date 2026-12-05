using System;
using System.ComponentModel;
using System.Data;
using System.Diagnostics;
using System.Drawing;
using System.IO;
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

public class Recepciones : Form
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

	private Label label1;

	private SpinEdit txtAño;

	public LookUpEdit txtMes;

	private Label label2;

	private ToolStripMenuItem importarFacturaToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem3;

	private OpenFileDialog openFileDialog1;

	public Recepciones()
	{
		InitializeComponent();
	}

	private void Recepciones_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		((BaseEdit)txtAño).EditValue = DateTime.Today.Year;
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
		((BaseEdit)txtMes).EditValue = "0";
		((ColumnView)gridView1).Columns["Importe"].Summary.Add((SummaryItemType)0, "Importe", "{0:c}");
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
				Ado1.SelecionSQL = "SELECT * FROM ConsultaRecepciones WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " ORDER BY [No]";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT * FROM ConsultaRecepciones WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " AND Month(Fecha)=" + ((BaseEdit)txtMes).EditValue.ToString() + " ORDER BY [No]";
			}
			Ado1.Inicializar();
			gridControl1.DataSource = Ado1.Tabla;
			((ColumnView)gridView1).Columns["Inventariada"].Width = 50;
			((ColumnView)gridView1).Columns["Importe"].Caption = "Importe Costo";
			((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatString = "c";
			((ColumnView)gridView1).Columns["No"].BestFit();
		}
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Recepciones_Nueva recepciones_Nueva = new Recepciones_Nueva(0);
		if (recepciones_Nueva.ShowDialog() == DialogResult.OK)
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
			int idRecepcionP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			Recepciones_Nueva recepciones_Nueva = new Recepciones_Nueva(idRecepcionP);
			if (recepciones_Nueva.ShowDialog() == DialogResult.OK)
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
			if (MessageBox.Show("¿ Está seguro que desea eliminar esta Recepción ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
			{
				Ado1.SelecionSQL = "DELETE FROM Recepciones WHERE IdRecepcion=" + num;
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

	private void importarFacturaToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (MessageBox.Show("¿ Está seguro que desea Importar una Factura ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes && openFileDialog1.ShowDialog() == DialogResult.OK)
		{
			Utilidades.UnZipFile(openFileDialog1.FileName, Application.StartupPath + "\\Export.mdb");
			while (!File.Exists(Application.StartupPath + "\\Export.mdb"))
			{
			}
			AdoFacil adoFacil = new AdoFacil();
			adoFacil.MDBLocalizacion = Application.StartupPath + "\\Export.mdb";
			Ado1.SelecionSQL = "SELECT * FROM Recepciones WHERE IdRecepcion=0";
			Ado1.Inicializar();
			Ado1.Nuevo();
			Ado1.Registro("Departamento", "1");
			Ado1.Registro("Fecha", DateTime.Today.ToShortDateString());
			Ado1.Registro("Inventariada", "False");
			Ado1.Registro("Observaciones", "Importación del fichero " + Path.GetFileName(openFileDialog1.FileName));
			Ado1.Salvar();
			Ado1.SelecionSQL = "SELECT MAX(IdRecepcion) AS Ultimo FROM Recepciones";
			Ado1.Inicializar();
			string valor = Ado1.Registro("Ultimo");
			adoFacil.SelecionSQL = "SELECT * FROM Salidas_Detalle";
			adoFacil.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM Recepciones_Detalle WHERE IdRecepcion=0";
			Ado1.Inicializar();
			for (int i = 0; i < adoFacil.CantRegistro; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdRecepcion", valor);
				Ado1.Registro("Codigo", adoFacil.Tabla.Rows[i]["Codigo"].ToString());
				Ado1.Registro("PCosto", adoFacil.Tabla.Rows[i]["PCosto"].ToString());
				Ado1.Registro("Cantidad", adoFacil.Tabla.Rows[i]["Cantidad"].ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			CargarDatos();
			MessageBox.Show("Importación exitosa !", "Importar Factura", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
			File.Delete(Application.StartupPath + "\\Export.mdb");
			((ColumnView)gridView1).FocusedRowHandle = ((BaseView)gridView1).RowCount - 1;
		}
	}

	private void gridView1_RowCellClick(object sender, RowCellClickEventArgs e)
	{
		if (e.Column.FieldName == "detalle")
		{
			int idP = (int)((ColumnView)gridView1).GetRowCellValue(((RowClickEventArgs)e).RowHandle, ((ColumnView)gridView1).Columns["No"]);
			Recepciones_Detalle recepciones_Detalle = new Recepciones_Detalle(idP);
			recepciones_Detalle.ShowDialog();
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
		//IL_0091: Unknown result type (might be due to invalid IL or missing references)
		//IL_009b: Expected Obj, but got Unknown
		//IL_00a7: Unknown result type (might be due to invalid IL or missing references)
		//IL_00b1: Expected Obj, but got Unknown
		//IL_00b2: Unknown result type (might be due to invalid IL or missing references)
		//IL_00bc: Expected Obj, but got Unknown
		//IL_054a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0554: Expected Obj, but got Unknown
		//IL_0654: Unknown result type (might be due to invalid IL or missing references)
		//IL_065a: Expected Obj, but got Unknown
		//IL_0725: Unknown result type (might be due to invalid IL or missing references)
		//IL_072b: Expected Obj, but got Unknown
		//IL_0758: Unknown result type (might be due to invalid IL or missing references)
		//IL_075e: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Recepciones));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.importarFacturaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem3 = new System.Windows.Forms.ToolStripSeparator();
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem2 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.label1 = new System.Windows.Forms.Label();
		this.txtAño = new SpinEdit();
		this.txtMes = new LookUpEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.openFileDialog1 = new System.Windows.Forms.OpenFileDialog();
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
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 1;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[8] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem1, this.importarFacturaToolStripMenuItem, this.toolStripMenuItem3, this.imprimirToolStripMenuItem, this.toolStripMenuItem2, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(163, 132);
		this.contextMenuStrip1.Opening += new System.ComponentModel.CancelEventHandler(this.contextMenuStrip1_Opening);
		this.nuevoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevoToolStripMenuItem.Name = "nuevoToolStripMenuItem";
		this.nuevoToolStripMenuItem.Size = new System.Drawing.Size(162, 22);
		this.nuevoToolStripMenuItem.Text = "Nueva";
		this.nuevoToolStripMenuItem.Click += new System.EventHandler(this.nuevoToolStripMenuItem_Click);
		this.modificarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.EditTableHS;
		this.modificarToolStripMenuItem.Name = "modificarToolStripMenuItem";
		this.modificarToolStripMenuItem.Size = new System.Drawing.Size(162, 22);
		this.modificarToolStripMenuItem.Text = "Modificar";
		this.modificarToolStripMenuItem.Click += new System.EventHandler(this.modificarToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(159, 6);
		this.toolStripMenuItem1.Visible = false;
		this.importarFacturaToolStripMenuItem.Image = OptimaVentas.Properties.Resources.export_48px;
		this.importarFacturaToolStripMenuItem.Name = "importarFacturaToolStripMenuItem";
		this.importarFacturaToolStripMenuItem.Size = new System.Drawing.Size(162, 22);
		this.importarFacturaToolStripMenuItem.Text = "Importar Factura";
		this.importarFacturaToolStripMenuItem.Visible = false;
		this.importarFacturaToolStripMenuItem.Click += new System.EventHandler(this.importarFacturaToolStripMenuItem_Click);
		this.toolStripMenuItem3.Name = "toolStripMenuItem3";
		this.toolStripMenuItem3.Size = new System.Drawing.Size(159, 6);
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(162, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir Listado";
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		this.toolStripMenuItem2.Name = "toolStripMenuItem2";
		this.toolStripMenuItem2.Size = new System.Drawing.Size(159, 6);
		this.eliminarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.eliminarToolStripMenuItem.Name = "eliminarToolStripMenuItem";
		this.eliminarToolStripMenuItem.Size = new System.Drawing.Size(162, 22);
		this.eliminarToolStripMenuItem.Text = "Eliminar";
		this.eliminarToolStripMenuItem.Click += new System.EventHandler(this.eliminarToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		this.gridView1.RowCellClick += new RowCellClickEventHandler(this.gridView1_RowCellClick);
		this.label1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.label1.AutoSize = true;
		this.label1.BackColor = System.Drawing.Color.Transparent;
		this.label1.Location = new System.Drawing.Point(866, 11);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(26, 13);
		this.label1.TabIndex = 2;
		this.label1.Text = "Año";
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
		((System.Windows.Forms.Control)(object)this.txtAño).TabIndex = 5;
		((BaseEdit)this.txtAño).EditValueChanged += new System.EventHandler(this.txtAño_EditValueChanged);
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
		this.openFileDialog1.Filter = "Facturas|Factura*.zip";
		this.openFileDialog1.Title = "Selecione el fichero que desee importar";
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
		base.Name = "Recepciones";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Recepciones";
		base.Load += new System.EventHandler(this.Recepciones_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtAño.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtMes.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
