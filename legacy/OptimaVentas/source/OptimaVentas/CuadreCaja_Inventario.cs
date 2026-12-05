using System;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Printing;
using System.Windows.Forms;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Columns;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class CuadreCaja_Inventario : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private Button bImprimir;

	public CuadreCaja_Inventario()
	{
		InitializeComponent();
	}

	private void CuadreCaja_Load(object sender, EventArgs e)
	{
		//IL_00a2: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ac: Expected Obj, but got Unknown
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT ConsultaExistencias.IdProducto, ConsultaExistencias.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.Saldo AS Existencia, IIf(Sum(TEMP.Cant) Is Null,0,Sum(TEMP.Cant)) AS Vendido, ConsultaExistencias.Saldo-IIf(Sum(TEMP.Cant) Is Null,0,Sum(TEMP.Cant)) AS Final, Abs(ConsultaExistencias.Saldo)+IIf(Sum(TEMP.Cant) Is Null,0,Sum(TEMP.Cant)) AS Mostrar\r\n                                FROM ConsultaExistencias LEFT JOIN TEMP ON ConsultaExistencias.Codigo = TEMP.Codigo\r\n                                WHERE (((ConsultaExistencias.Departamento)=2) AND ((ConsultaExistencias.Activo)=True))\r\n                                GROUP BY ConsultaExistencias.IdProducto, ConsultaExistencias.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.Saldo\r\n                                ORDER BY ConsultaExistencias.Nombre;";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["IdProducto"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Mostrar"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Mostrar"].FilterInfo = new ColumnFilterInfo("Mostrar>0");
		gridView1.BestFitColumns();
	}

	private void bImprimir_Click(object sender, EventArgs e)
	{
		string text = "FECHA: " + DateTime.Today.ToShortDateString() + "\n\n";
		for (int i = 0; i < Ado1.CantRegistro; i++)
		{
			if (Math.Abs(Convert.ToDecimal(Ado1.Tabla.Rows[i]["Existencia"])) + Convert.ToDecimal(Ado1.Tabla.Rows[i]["Vendido"]) > 0m)
			{
				text = text + Ado1.Tabla.Rows[i]["Nombre"].ToString().Substring(0, Math.Min(20, Ado1.Tabla.Rows[i]["Nombre"].ToString().Length)) + "\n";
				string text2 = text;
				text = text2 + "Ini: " + Ado1.Tabla.Rows[i]["Existencia"].ToString() + ", Venta: " + Ado1.Tabla.Rows[i]["Vendido"].ToString() + ", Fin: " + Ado1.Tabla.Rows[i]["Final"].ToString() + "\n";
			}
		}
		PrintDocument printDocument = new PrintDocument();
		Font font = new Font("Times New Roman", 11f);
		RectangleF layoutArea = default;
		ref RectangleF reference = ref layoutArea;
		reference = new RectangleF(0f, 0f, printDocument.DefaultPageSettings.PrintableArea.Width - 1f, printDocument.DefaultPageSettings.PrintableArea.Height - 1f);
		SizeF layoutSize = layoutArea.Size;
		layoutSize.Height -= font.GetHeight();
		SolidBrush brush = new SolidBrush(Color.Black);
		string remainingText = text;
		printDocument.PrintPage += (object obj, PrintPageEventArgs e2) =>
		{
			SizeF sizeF = e2.Graphics.MeasureString(remainingText, font, layoutSize, StringFormat.GenericDefault, out var charactersFitted, out var _);
			string s = remainingText.Substring(0, charactersFitted);
			remainingText = remainingText.Substring(charactersFitted).Trim();
			e2.Graphics.DrawString(s, font, brush, layoutArea);
			e2.HasMorePages = remainingText.Length > 0;
		};
		printDocument.Print();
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
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		this.bImprimir = new System.Windows.Forms.Button();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.gridControl1).Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 34);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(985, 627);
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
		this.bImprimir.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImprimir.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bImprimir.Image = OptimaVentas.Properties.Resources.print;
		this.bImprimir.Location = new System.Drawing.Point(904, 12);
		this.bImprimir.Name = "bImprimir";
		this.bImprimir.Size = new System.Drawing.Size(68, 56);
		this.bImprimir.TabIndex = 48;
		this.bImprimir.TabStop = false;
		this.bImprimir.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bImprimir.UseVisualStyleBackColor = true;
		this.bImprimir.Click += new System.EventHandler(this.bImprimir_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 661);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.MinimizeBox = false;
		base.Name = "CuadreCaja_Inventario";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Inventario";
		base.Load += new System.EventHandler(this.CuadreCaja_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
	}
}
