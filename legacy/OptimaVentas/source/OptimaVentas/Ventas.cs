using System;
using System.ComponentModel;
using System.Data;
using System.Diagnostics;
using System.Drawing;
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

public class Ventas : Form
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

	private ToolStripMenuItem exportarPDFToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem3;

	private ToolStripMenuItem pagarToolStripMenuItem;

	public LookUpEdit txtMes;

	private Label label2;

	private ToolStripMenuItem chequearExistenciaToolStripMenuItem;

	public Ventas()
	{
		InitializeComponent();
	}

	private void Ventas_Load(object sender, EventArgs e)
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
		((ColumnView)gridView1).Columns["Extracciones"].Summary.Add((SummaryItemType)0, "Extracciones", "{0:c}");
		((ColumnView)gridView1).Columns["TOTAL"].Summary.Add((SummaryItemType)0, "TOTAL", "{0:c}");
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
				Ado1.SelecionSQL = "SELECT [No], Departamento, Fecha, Importe, Extracciones, TOTAL, Inventariada, Observaciones\r\n                                    FROM ConsultaVentas WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " ORDER BY [No]";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT [No], Departamento, Fecha, Importe, Extracciones, TOTAL, Inventariada, Observaciones\r\n                                    FROM ConsultaVentas WHERE Year(Fecha)=" + ((BaseEdit)txtAño).EditValue.ToString() + " AND Month(Fecha)=" + ((BaseEdit)txtMes).EditValue.ToString() + " ORDER BY [No]";
			}
			Ado1.Inicializar();
			gridControl1.DataSource = Ado1.Tabla;
			((ColumnView)gridView1).Columns["Importe"].Caption = "Importe Venta";
			((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatString = "c";
			((ColumnView)gridView1).Columns["Extracciones"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["Extracciones"].DisplayFormat.FormatString = "c";
			((ColumnView)gridView1).Columns["TOTAL"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["TOTAL"].DisplayFormat.FormatString = "c";
			((ColumnView)gridView1).Columns["No"].BestFit();
		}
	}

	private void nuevoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Ventas_Nueva ventas_Nueva = new Ventas_Nueva(0);
		if (ventas_Nueva.ShowDialog() == DialogResult.OK)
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
			int idVentaP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			Ventas_Nueva ventas_Nueva = new Ventas_Nueva(idVentaP);
			if (ventas_Nueva.ShowDialog() == DialogResult.OK)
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
			if (MessageBox.Show("¿ Está seguro que desea eliminar esta Venta ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
			{
				Ado1.SelecionSQL = "DELETE FROM Ventas WHERE IdVenta=" + num;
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
			pagarToolStripMenuItem.Enabled = Convert.ToBoolean(((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Consignacion"]));
			chequearExistenciaToolStripMenuItem.Enabled = !Convert.ToBoolean(((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Inventariada"]));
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

	private void exportarPDFToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			int idVentaP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			Ventas_PDF ventas_PDF = new Ventas_PDF(idVentaP);
			ventas_PDF.ShowDialog();
		}
	}

	private void pagarToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			int focusedRowHandle = ((ColumnView)gridView1).FocusedRowHandle;
			int num = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			decimal importe = Convert.ToDecimal(((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Importe"]));
			decimal pagado = Convert.ToDecimal(((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["Pagado"]));
			Ventas_Pagado ventas_Pagado = new Ventas_Pagado(importe, pagado);
			if (ventas_Pagado.ShowDialog() == DialogResult.OK)
			{
				Ado1.SelecionSQL = "SELECT * FROM Ventas WHERE IdVenta=" + num;
				Ado1.Inicializar();
				Ado1.Registro("Pagado", ((BaseEdit)ventas_Pagado.txtPagado).EditValue.ToString());
				Ado1.Salvar();
				CargarDatos();
				((ColumnView)gridView1).FocusedRowHandle = focusedRowHandle;
			}
		}
	}

	private void gridView1_RowCellStyle(object sender, RowCellStyleEventArgs e)
	{
	}

	private void chequearExistenciaToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (!gridView1.IsGroupRow(((ColumnView)gridView1).FocusedRowHandle) && !gridView1.IsFilterRow(((ColumnView)gridView1).FocusedRowHandle) && ((BaseView)gridView1).RowCount > 0)
		{
			int idVentaP = (int)((ColumnView)gridView1).GetRowCellValue(((ColumnView)gridView1).FocusedRowHandle, ((ColumnView)gridView1).Columns["No"]);
			Ventas_ProductosRebajados ventas_ProductosRebajados = new Ventas_ProductosRebajados(idVentaP);
			ventas_ProductosRebajados.ShowDialog();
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
		//IL_009c: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a6: Expected Obj, but got Unknown
		//IL_00a7: Unknown result type (might be due to invalid IL or missing references)
		//IL_00b1: Expected Obj, but got Unknown
		//IL_00bd: Unknown result type (might be due to invalid IL or missing references)
		//IL_00c7: Expected Obj, but got Unknown
		//IL_05bf: Unknown result type (might be due to invalid IL or missing references)
		//IL_05c9: Expected Obj, but got Unknown
		//IL_0641: Unknown result type (might be due to invalid IL or missing references)
		//IL_0647: Expected Obj, but got Unknown
		//IL_079a: Unknown result type (might be due to invalid IL or missing references)
		//IL_07a0: Expected Obj, but got Unknown
		//IL_07cd: Unknown result type (might be due to invalid IL or missing references)
		//IL_07d3: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Ventas));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.nuevoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.modificarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem3 = new System.Windows.Forms.ToolStripSeparator();
		this.pagarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.exportarPDFToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem2 = new System.Windows.Forms.ToolStripSeparator();
		this.eliminarToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.txtAño = new SpinEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtMes = new LookUpEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.chequearExistenciaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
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
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[10] { this.nuevoToolStripMenuItem, this.modificarToolStripMenuItem, this.toolStripMenuItem3, this.chequearExistenciaToolStripMenuItem, this.pagarToolStripMenuItem, this.toolStripMenuItem1, this.exportarPDFToolStripMenuItem, this.imprimirToolStripMenuItem, this.toolStripMenuItem2, this.eliminarToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(181, 176);
		this.contextMenuStrip1.Opening += new System.ComponentModel.CancelEventHandler(this.contextMenuStrip1_Opening);
		this.nuevoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.nuevoToolStripMenuItem.Name = "nuevoToolStripMenuItem";
		this.nuevoToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.nuevoToolStripMenuItem.Text = "Nueva";
		this.nuevoToolStripMenuItem.Click += new System.EventHandler(this.nuevoToolStripMenuItem_Click);
		this.modificarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.EditTableHS;
		this.modificarToolStripMenuItem.Name = "modificarToolStripMenuItem";
		this.modificarToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.modificarToolStripMenuItem.Text = "Modificar";
		this.modificarToolStripMenuItem.Click += new System.EventHandler(this.modificarToolStripMenuItem_Click);
		this.toolStripMenuItem3.Name = "toolStripMenuItem3";
		this.toolStripMenuItem3.Size = new System.Drawing.Size(177, 6);
		this.pagarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Igresos;
		this.pagarToolStripMenuItem.Name = "pagarToolStripMenuItem";
		this.pagarToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.pagarToolStripMenuItem.Text = "Pagar";
		this.pagarToolStripMenuItem.Visible = false;
		this.pagarToolStripMenuItem.Click += new System.EventHandler(this.pagarToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(177, 6);
		this.exportarPDFToolStripMenuItem.Image = OptimaVentas.Properties.Resources.MicrosoftEdgePDF_targetsize_32;
		this.exportarPDFToolStripMenuItem.Name = "exportarPDFToolStripMenuItem";
		this.exportarPDFToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.exportarPDFToolStripMenuItem.Text = "Exportar PDF";
		this.exportarPDFToolStripMenuItem.Click += new System.EventHandler(this.exportarPDFToolStripMenuItem_Click);
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir Listado";
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		this.toolStripMenuItem2.Name = "toolStripMenuItem2";
		this.toolStripMenuItem2.Size = new System.Drawing.Size(177, 6);
		this.eliminarToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.eliminarToolStripMenuItem.Name = "eliminarToolStripMenuItem";
		this.eliminarToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.eliminarToolStripMenuItem.Text = "Eliminar";
		this.eliminarToolStripMenuItem.Click += new System.EventHandler(this.eliminarToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		this.gridView1.RowCellStyle += new RowCellStyleEventHandler(this.gridView1_RowCellStyle);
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
		((System.Windows.Forms.Control)(object)this.txtMes).TabIndex = 11;
		((BaseEdit)this.txtMes).TabStop = false;
		((BaseEdit)this.txtMes).EditValueChanged += new System.EventHandler(this.txtMes_EditValueChanged);
		this.label2.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.label2.AutoSize = true;
		this.label2.BackColor = System.Drawing.Color.Transparent;
		this.label2.Location = new System.Drawing.Point(701, 11);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(27, 13);
		this.label2.TabIndex = 10;
		this.label2.Text = "Mes";
		this.chequearExistenciaToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Flag_blueHS;
		this.chequearExistenciaToolStripMenuItem.Name = "chequearExistenciaToolStripMenuItem";
		this.chequearExistenciaToolStripMenuItem.Size = new System.Drawing.Size(180, 22);
		this.chequearExistenciaToolStripMenuItem.Text = "Chequear Existencia";
		this.chequearExistenciaToolStripMenuItem.Click += new System.EventHandler(this.chequearExistenciaToolStripMenuItem_Click);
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
		base.Name = "Ventas";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Ventas";
		base.Load += new System.EventHandler(this.Ventas_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtAño.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtMes.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
