using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using DevExpress.XtraPrinting;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Submayor : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem imprimirToolStripMenuItem;

	private Panel panel1;

	private Label label1;

	public LookUpEdit txtProducto;

	private DateEdit txtFecha1;

	private Label label4;

	private TextEdit txtUM;

	private Label label5;

	private Label label2;

	private SpinEdit txtExitencia;

	public Submayor()
	{
		InitializeComponent();
	}

	private void Submayor_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT Productos.Codigo, Nombre AS Producto, UM.UM\r\n                                FROM UM INNER JOIN Productos ON UM.IdUM = Productos.UM\r\n                                WHERE (((Productos.Activo)=True)) ORDER BY Productos.Nombre;";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DisplayMember = "Producto";
		((RepositoryItemLookUpEditBase)txtProducto.Properties).ValueMember = "Codigo";
		txtFecha1.DateTime = new DateTime(DateTime.Today.Year, 1, 1);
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

	private void txtFecha1_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void txtProducto_EditValueChanged(object sender, EventArgs e)
	{
		if (((BaseEdit)txtProducto).EditValue != null)
		{
			((Control)(object)txtUM).Text = txtProducto.GetColumnValue("UM").ToString();
			CargarDatos();
		}
	}

	private void CargarDatos()
	{
		if (((BaseEdit)txtFecha1).EditValue != null && ((BaseEdit)txtProducto).EditValue != null)
		{
			Ado1.SelecionSQL = "SELECT Sum(ConsultaExistencias.Saldo) AS SumaDeSaldo FROM ConsultaExistencias\r\n                                    WHERE (((ConsultaExistencias.Codigo)=" + ((BaseEdit)txtProducto).EditValue.ToString() + "));";
			Ado1.Inicializar();
			if (Ado1.Registro("SumaDeSaldo") != "")
			{
				((BaseEdit)txtExitencia).EditValue = Convert.ToDecimal(Ado1.Registro("SumaDeSaldo"));
			}
			else
			{
				((BaseEdit)txtExitencia).EditValue = 0;
			}
			Ado1.SelecionSQL = "SELECT Submayor.Fecha, Submayor.Movimiento, Submayor.Departamento, Submayor.Cantidad FROM Submayor\r\n                                    WHERE (((Submayor.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "#) AND ((Submayor.Codigo)=" + ((BaseEdit)txtProducto).EditValue.ToString() + ")) ORDER BY Submayor.Fecha, Submayor.Movimiento;";
			Ado1.Inicializar();
			gridControl1.DataSource = Ado1.Tabla;
			((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
			gridView1.BestFitColumns();
		}
	}

	private void gridView1_CustomColumnDisplayText(object sender, CustomColumnDisplayTextEventArgs e)
	{
		if (e.Column.FieldName == "Movimiento" && e.Value != null && e.Value.ToString() == "I. Se rebajó por cuenta casa en")
		{
			e.DisplayText = "I. Se ajustó el inventario en";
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
		//IL_0044: Unknown result type (might be due to invalid IL or missing references)
		//IL_004e: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		//IL_0070: Unknown result type (might be due to invalid IL or missing references)
		//IL_007a: Expected Obj, but got Unknown
		//IL_0091: Unknown result type (might be due to invalid IL or missing references)
		//IL_009b: Expected Obj, but got Unknown
		//IL_009c: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a6: Expected Obj, but got Unknown
		//IL_0302: Unknown result type (might be due to invalid IL or missing references)
		//IL_030c: Expected Obj, but got Unknown
		//IL_04f8: Unknown result type (might be due to invalid IL or missing references)
		//IL_04fe: Expected Obj, but got Unknown
		//IL_0771: Unknown result type (might be due to invalid IL or missing references)
		//IL_0777: Expected Obj, but got Unknown
		//IL_07a4: Unknown result type (might be due to invalid IL or missing references)
		//IL_07aa: Expected Obj, but got Unknown
		//IL_07c1: Unknown result type (might be due to invalid IL or missing references)
		//IL_07c7: Expected Obj, but got Unknown
		//IL_08a8: Unknown result type (might be due to invalid IL or missing references)
		//IL_08ae: Expected Obj, but got Unknown
		//IL_08d6: Unknown result type (might be due to invalid IL or missing references)
		//IL_08dc: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Submayor));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.panel1 = new System.Windows.Forms.Panel();
		this.label2 = new System.Windows.Forms.Label();
		this.txtExitencia = new SpinEdit();
		this.txtUM = new TextEdit();
		this.label5 = new System.Windows.Forms.Label();
		this.label1 = new System.Windows.Forms.Label();
		this.txtProducto = new LookUpEdit();
		this.txtFecha1 = new DateEdit();
		this.label4 = new System.Windows.Forms.Label();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtExitencia.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtUM.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 60);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 641);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 1;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[1] { this.imprimirToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(121, 26);
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(120, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir";
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		this.gridView1.OptionsView.ShowGroupPanel = false;
		((ColumnView)this.gridView1).CustomColumnDisplayText += new CustomColumnDisplayTextEventHandler(this.gridView1_CustomColumnDisplayText);
		this.panel1.BackColor = System.Drawing.SystemColors.Control;
		this.panel1.Controls.Add(this.label2);
		this.panel1.Controls.Add((System.Windows.Forms.Control)(object)this.txtExitencia);
		this.panel1.Controls.Add((System.Windows.Forms.Control)(object)this.txtUM);
		this.panel1.Controls.Add(this.label5);
		this.panel1.Controls.Add(this.label1);
		this.panel1.Controls.Add((System.Windows.Forms.Control)(object)this.txtProducto);
		this.panel1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha1);
		this.panel1.Controls.Add(this.label4);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Top;
		this.panel1.Location = new System.Drawing.Point(0, 0);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(984, 60);
		this.panel1.TabIndex = 0;
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(728, 9);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(88, 13);
		this.label2.TabIndex = 34;
		this.label2.Text = "Existencia Actual";
		SpinEdit val = this.txtExitencia;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtExitencia).Location = new System.Drawing.Point(731, 25);
		((System.Windows.Forms.Control)(object)this.txtExitencia).Name = "txtExitencia";
		((RepositoryItemButtonEdit)this.txtExitencia.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItem)this.txtExitencia.Properties).DisplayFormat.FormatString = "n2";
		((RepositoryItem)this.txtExitencia.Properties).DisplayFormat.FormatType = (FormatType)1;
		((RepositoryItemTextEdit)this.txtExitencia.Properties).Mask.EditMask = "n8";
		((RepositoryItem)this.txtExitencia.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtExitencia).Size = new System.Drawing.Size(105, 20);
		((System.Windows.Forms.Control)(object)this.txtExitencia).TabIndex = 33;
		((System.Windows.Forms.Control)(object)this.txtUM).Location = new System.Drawing.Point(640, 25);
		((System.Windows.Forms.Control)(object)this.txtUM).Name = "txtUM";
		((RepositoryItem)this.txtUM.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtUM.Properties).Appearance.Options.UseBackColor = true;
		this.txtUM.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtUM.Properties.MaxLength = 50;
		((RepositoryItem)this.txtUM.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtUM).Size = new System.Drawing.Size(85, 20);
		((System.Windows.Forms.Control)(object)this.txtUM).TabIndex = 32;
		((BaseEdit)this.txtUM).TabStop = false;
		this.label5.AutoSize = true;
		this.label5.Location = new System.Drawing.Point(637, 9);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(30, 13);
		this.label5.TabIndex = 31;
		this.label5.Text = "U.M.";
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(124, 9);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(50, 13);
		this.label1.TabIndex = 12;
		this.label1.Text = "Producto";
		((System.Windows.Forms.Control)(object)this.txtProducto).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtProducto).Location = new System.Drawing.Point(124, 25);
		((System.Windows.Forms.Control)(object)this.txtProducto).Name = "txtProducto";
		((RepositoryItemButtonEdit)this.txtProducto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtProducto.Properties.Columns.AddRange(new LookUpColumnInfo[2]
		{
			new LookUpColumnInfo("Producto", "Producto"),
			new LookUpColumnInfo("UM", "UM", 20, (FormatType)0, "", false, (HorzAlignment)0)
		});
		((RepositoryItem)this.txtProducto.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtProducto.Properties).ShowFooter = false;
		this.txtProducto.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtProducto).Size = new System.Drawing.Size(510, 20);
		((System.Windows.Forms.Control)(object)this.txtProducto).TabIndex = 0;
		((BaseEdit)this.txtProducto).EditValueChanged += new System.EventHandler(this.txtProducto_EditValueChanged);
		((BaseEdit)this.txtFecha1).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFecha1).Location = new System.Drawing.Point(15, 25);
		((System.Windows.Forms.Control)(object)this.txtFecha1).Name = "txtFecha1";
		((RepositoryItemTextEdit)this.txtFecha1.Properties).AllowNullInput = (DefaultBoolean)1;
		((RepositoryItemButtonEdit)this.txtFecha1.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemButtonEdit)this.txtFecha1.Properties.VistaTimeProperties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtFecha1).Size = new System.Drawing.Size(103, 20);
		((System.Windows.Forms.Control)(object)this.txtFecha1).TabIndex = 9;
		((BaseEdit)this.txtFecha1).EditValueChanged += new System.EventHandler(this.txtFecha1_EditValueChanged);
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(12, 9);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(38, 13);
		this.label4.TabIndex = 10;
		this.label4.Text = "Desde";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Controls.Add(this.panel1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Submayor";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Submayor";
		base.Load += new System.EventHandler(this.Submayor_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		this.panel1.ResumeLayout(false);
		this.panel1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtExitencia.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtUM.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
