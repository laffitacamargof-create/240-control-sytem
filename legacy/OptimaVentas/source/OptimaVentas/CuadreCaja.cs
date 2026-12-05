using System;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Printing;
using System.Windows.Forms;
using DevExpress.Data;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class CuadreCaja : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private string ValeImprimir = "";

	private IContainer components = null;

	private Button bImprimir;

	private Label label1;

	private SpinEdit txtTotal;

	private SpinEdit txtEfectivo;

	private Label label2;

	private SpinEdit txtTransferencia;

	private Label label3;

	private Label label4;

	private Button bDetalleTransferencias;

	private Button bVales;

	private Button bArqueo;

	private Button bInventario;

	private GridControl gridControl1;

	private GridView gridView1;

	private Button button1;

	public CuadreCaja()
	{
		InitializeComponent();
	}

	private void CuadreCaja_Load(object sender, EventArgs e)
	{
		AdoFacil adoFacil = new AdoFacil();
		adoFacil.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		adoFacil.SelecionSQL = "DELETE FROM TEMP";
		adoFacil.Inicializar_NoKey();
		adoFacil.SelecionSQL = "SELECT * FROM TEMP";
		adoFacil.Inicializar_NoKey();
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT Sum(POS_Detalle.Cantidad*POS_Detalle.PVenta) AS SumaDeImporte FROM POS_Detalle;";
		Ado1.Inicializar();
		if (Ado1.Registro("SumaDeImporte") != "")
		{
			decimal num = Convert.ToDecimal(Ado1.Registro("SumaDeImporte"));
			Ado1.SelecionSQL = "SELECT Sum(POS.TotalEfectivo) AS PE, Sum(POS.TotalTransferencia) AS PT FROM POS;";
			Ado1.Inicializar();
			decimal num2 = 0m;
			decimal num3 = 0m;
			if (Ado1.Registro("PE") != "")
			{
				num2 = Convert.ToDecimal(Ado1.Registro("PE"));
				num3 = Convert.ToDecimal(Ado1.Registro("PT"));
			}
			Ado1.SelecionSQL = "SELECT Sum(POS_Devolucion.TotalEfectivo) AS DE, Sum(POS_Devolucion.TotalTransferencia) AS DT FROM POS_Devolucion;";
			Ado1.Inicializar();
			decimal num4 = 0m;
			decimal num5 = 0m;
			if (Ado1.Registro("DE") != "")
			{
				num4 = Convert.ToDecimal(Ado1.Registro("DE"));
				num5 = Convert.ToDecimal(Ado1.Registro("DT"));
			}
			ValeImprimir = "VENTA TOTAL: " + num.ToString("c") + "\n\nEn Efectivo: " + num2.ToString("c") + " - D: " + num4.ToString("c") + "\nEn Transfer: " + num3.ToString("c") + " - D: " + num5.ToString("c");
			((BaseEdit)txtTotal).EditValue = num;
			((BaseEdit)txtEfectivo).EditValue = num2 - num4;
			((BaseEdit)txtTransferencia).EditValue = num3 - num5;
			Ado1.SelecionSQL = "SELECT POS.IdVenta, POS_Detalle.Codigo, POS_Detalle.Cantidad, POS_Detalle.PVenta\r\n                                    FROM POS INNER JOIN POS_Detalle ON POS.IdVenta = POS_Detalle.IdVenta\r\n                                    WHERE (((POS_Detalle.Cantidad)>0))";
			Ado1.Inicializar();
			for (int i = 0; i < Ado1.CantRegistro; i++)
			{
				adoFacil.Nuevo();
				adoFacil.Registro("Codigo", Ado1.Tabla.Rows[i]["Codigo"].ToString());
				adoFacil.Registro("Cant", Ado1.Tabla.Rows[i]["Cantidad"].ToString());
				adoFacil.Registro("PVenta", Ado1.Tabla.Rows[i]["PVenta"].ToString());
				adoFacil.SalvarMemoria();
			}
			adoFacil.ActualizarCambios();
			adoFacil.SelecionSQL = "SELECT TEMP.Codigo, CartasTecnicas.Nombre, TEMP.PVenta, Sum(TEMP.Cant) AS Cantidad, Sum(TEMP.Cant)*TEMP.PVenta AS Importe\r\n                                        FROM CartasTecnicas INNER JOIN TEMP ON CartasTecnicas.Codigo = TEMP.Codigo\r\n                                        GROUP BY TEMP.Codigo, CartasTecnicas.Nombre, TEMP.PVenta\r\n                                        ORDER BY TEMP.Codigo;";
			adoFacil.Inicializar();
			gridControl1.DataSource = adoFacil.Tabla;
			((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatString = "c";
			((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
			((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatType = (FormatType)1;
			((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatString = "c";
			((ColumnView)gridView1).Columns["Importe"].Summary.Add((SummaryItemType)0, "Importe", "{0:c}");
			gridView1.BestFitColumns();
		}
	}

	private void bImprimir_Click(object sender, EventArgs e)
	{
		try
		{
			Ado1.SelecionSQL = "SELECT Sum(POS_Detalle.Cantidad*POS_Detalle.PVenta) AS SumaDeImporte FROM POS_Detalle;";
			Ado1.Inicializar();
			if (Ado1.Registro("SumaDeImporte") != "")
			{
				decimal num = Convert.ToDecimal(Ado1.Registro("SumaDeImporte"));
				Ado1.SelecionSQL = "SELECT Sum(POS.TotalEfectivo) AS PE, Sum(POS.TotalTransferencia) AS PT FROM POS;";
				Ado1.Inicializar();
				decimal num2 = 0m;
				decimal num3 = 0m;
				if (Ado1.Registro("PE") != "")
				{
					num2 = Convert.ToDecimal(Ado1.Registro("PE"));
					num3 = Convert.ToDecimal(Ado1.Registro("PT"));
				}
				Ado1.SelecionSQL = "SELECT Sum(POS_Devolucion.TotalEfectivo) AS DE, Sum(POS_Devolucion.TotalTransferencia) AS DT FROM POS_Devolucion;";
				Ado1.Inicializar();
				decimal num4 = 0m;
				decimal num5 = 0m;
				if (Ado1.Registro("DE") != "")
				{
					num4 = Convert.ToDecimal(Ado1.Registro("DE"));
					num5 = Convert.ToDecimal(Ado1.Registro("DT"));
				}
				ValeImprimir = "VENTA TOTAL: " + num.ToString("c") + "\n\nEn Efectivo: " + num2.ToString("c") + " - D: " + num4.ToString("c") + "\nEn Transfer: " + num3.ToString("c") + " - D: " + num5.ToString("c") + "\n\nTotal: " + (num2 + num3 - num4 - num5).ToString("c");
				switch (MessageBox.Show(ValeImprimir + "\n\n¿ Imprimirlo con detalle ?", "Cuadre de Caja", MessageBoxButtons.YesNoCancel, MessageBoxIcon.Asterisk))
				{
				case DialogResult.Yes:
				{
					AdoFacil adoFacil = new AdoFacil();
					adoFacil.MDBLocalizacion = Application.StartupPath + "\\data.cab";
					adoFacil.SelecionSQL = "SELECT TEMP.Codigo, CartasTecnicas.Nombre, TEMP.PVenta, Sum(TEMP.Cant) AS Cantidad, Sum(TEMP.Cant)*TEMP.PVenta AS Importe\r\n                                                FROM CartasTecnicas INNER JOIN TEMP ON CartasTecnicas.Codigo = TEMP.Codigo\r\n                                                GROUP BY TEMP.Codigo, CartasTecnicas.Nombre, TEMP.PVenta\r\n                                                ORDER BY TEMP.Codigo;";
					adoFacil.Inicializar();
					ValeImprimir += "\n\n\nVENTA DETALLE\n\n";
					for (int num6 = 0; num6 < adoFacil.CantRegistro; num6++)
					{
						string valeImprimir = ValeImprimir;
						ValeImprimir = valeImprimir + Convert.ToDecimal(adoFacil.Tabla.Rows[num6]["Cantidad"]).ToString("n4") + " - " + adoFacil.Tabla.Rows[num6]["Nombre"].ToString() + "\n";
					}
					PrintDocument printDocument = new PrintDocument();
					Font font2 = new Font("Times New Roman", 11f);
					RectangleF layoutArea2 = default;
					ref RectangleF reference2 = ref layoutArea2;
					reference2 = new RectangleF(0f, 0f, printDocument.DefaultPageSettings.PrintableArea.Width - 1f, printDocument.DefaultPageSettings.PrintableArea.Height - 1f);
					SizeF layoutSize2 = layoutArea2.Size;
					layoutSize2.Height -= font2.GetHeight();
					SolidBrush brush2 = new SolidBrush(Color.Black);
					string remainingText2 = "Cuadre de Caja\n" + DateTime.Today.ToShortDateString() + "\n\n" + ValeImprimir;
					printDocument.PrintPage += (object obj, PrintPageEventArgs e2) =>
					{
						SizeF sizeF = e2.Graphics.MeasureString(remainingText2, font2, layoutSize2, StringFormat.GenericDefault, out var charactersFitted, out var _);
						string s = remainingText2.Substring(0, charactersFitted);
						remainingText2 = remainingText2.Substring(charactersFitted).Trim();
						e2.Graphics.DrawString(s, font2, brush2, layoutArea2);
						e2.HasMorePages = remainingText2.Length > 0;
					};
					printDocument.Print();
					break;
				}
				case DialogResult.No:
				{
					PrintDocument printDocument = new PrintDocument();
					Font font = new Font("Times New Roman", 11f);
					Margins margins = printDocument.DefaultPageSettings.Margins;
					RectangleF layoutArea = default;
					ref RectangleF reference = ref layoutArea;
					reference = new RectangleF(0f, 0f, printDocument.DefaultPageSettings.PrintableArea.Width - (float)margins.Right, printDocument.DefaultPageSettings.PrintableArea.Height - (float)margins.Bottom);
					SizeF layoutSize = layoutArea.Size;
					layoutSize.Height -= font.GetHeight();
					SolidBrush brush = new SolidBrush(Color.Black);
					string remainingText = "Cuadre de Caja\n" + DateTime.Today.ToShortDateString() + "\n\n" + ValeImprimir + "\n\n.";
					printDocument.PrintPage += (object obj, PrintPageEventArgs e2) =>
					{
						SizeF sizeF = e2.Graphics.MeasureString(remainingText, font, layoutSize, StringFormat.GenericDefault, out var charactersFitted, out var _);
						string s = remainingText.Substring(0, charactersFitted);
						remainingText = remainingText.Substring(charactersFitted).Trim();
						e2.Graphics.DrawString(s, font, brush, layoutArea);
						e2.HasMorePages = remainingText.Length > 0;
					};
					printDocument.Print();
					break;
				}
				}
			}
			else
			{
				MessageBox.Show("No hay ventas aún", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
			}
		}
		catch (Exception ex)
		{
			MessageBox.Show(ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
		}
	}

	private void bDetalleTransferencias_Click(object sender, EventArgs e)
	{
		CuadreCaja_Transferencias cuadreCaja_Transferencias = new CuadreCaja_Transferencias();
		cuadreCaja_Transferencias.ShowDialog();
	}

	private void bArqueo_Click(object sender, EventArgs e)
	{
		ArqueoCUP arqueoCUP = new ArqueoCUP(0, Convert.ToDecimal(((BaseEdit)txtEfectivo).EditValue));
		arqueoCUP.ShowDialog();
	}

	private void bVales_Click(object sender, EventArgs e)
	{
		CuadreCaja_Vales cuadreCaja_Vales = new CuadreCaja_Vales();
		cuadreCaja_Vales.ShowDialog();
	}

	private void bInventario_Click(object sender, EventArgs e)
	{
		CuadreCaja_Inventario cuadreCaja_Inventario = new CuadreCaja_Inventario();
		cuadreCaja_Inventario.ShowDialog();
	}

	private void button1_Click(object sender, EventArgs e)
	{
		CuadreCaja_Devoluciones cuadreCaja_Devoluciones = new CuadreCaja_Devoluciones();
		cuadreCaja_Devoluciones.ShowDialog();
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
		//IL_0018: Unknown result type (might be due to invalid IL or missing references)
		//IL_0022: Expected Obj, but got Unknown
		//IL_0023: Unknown result type (might be due to invalid IL or missing references)
		//IL_002d: Expected Obj, but got Unknown
		//IL_0039: Unknown result type (might be due to invalid IL or missing references)
		//IL_0043: Expected Obj, but got Unknown
		//IL_0086: Unknown result type (might be due to invalid IL or missing references)
		//IL_0090: Expected Obj, but got Unknown
		//IL_0091: Unknown result type (might be due to invalid IL or missing references)
		//IL_009b: Expected Obj, but got Unknown
		//IL_031d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0323: Expected Obj, but got Unknown
		//IL_0492: Unknown result type (might be due to invalid IL or missing references)
		//IL_0498: Expected Obj, but got Unknown
		//IL_068f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0695: Expected Obj, but got Unknown
		this.bImprimir = new System.Windows.Forms.Button();
		this.label1 = new System.Windows.Forms.Label();
		this.txtTotal = new SpinEdit();
		this.txtEfectivo = new SpinEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtTransferencia = new SpinEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.label4 = new System.Windows.Forms.Label();
		this.bDetalleTransferencias = new System.Windows.Forms.Button();
		this.bVales = new System.Windows.Forms.Button();
		this.bArqueo = new System.Windows.Forms.Button();
		this.bInventario = new System.Windows.Forms.Button();
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		this.button1 = new System.Windows.Forms.Button();
		((System.ComponentModel.ISupportInitialize)this.txtTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtEfectivo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtTransferencia.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		this.bImprimir.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImprimir.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bImprimir.Image = OptimaVentas.Properties.Resources.print;
		this.bImprimir.Location = new System.Drawing.Point(928, 12);
		this.bImprimir.Name = "bImprimir";
		this.bImprimir.Size = new System.Drawing.Size(68, 56);
		this.bImprimir.TabIndex = 47;
		this.bImprimir.TabStop = false;
		this.bImprimir.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bImprimir.UseVisualStyleBackColor = true;
		this.bImprimir.Click += new System.EventHandler(this.bImprimir_Click);
		this.label1.AutoSize = true;
		this.label1.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.label1.Location = new System.Drawing.Point(12, 9);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(127, 20);
		this.label1.TabIndex = 48;
		this.label1.Text = "VENTA TOTAL";
		SpinEdit val = this.txtTotal;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTotal).Location = new System.Drawing.Point(16, 32);
		((System.Windows.Forms.Control)(object)this.txtTotal).Name = "txtTotal";
		((RepositoryItem)this.txtTotal.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f, System.Drawing.FontStyle.Bold);
		((RepositoryItem)this.txtTotal.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTotal.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTotal.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtTotal.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItem)this.txtTotal.Properties).DisplayFormat.FormatString = "c";
		((RepositoryItem)this.txtTotal.Properties).DisplayFormat.FormatType = (FormatType)1;
		((RepositoryItemTextEdit)this.txtTotal.Properties).Mask.EditMask = "c";
		((RepositoryItem)this.txtTotal.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtTotal).Size = new System.Drawing.Size(165, 26);
		((System.Windows.Forms.Control)(object)this.txtTotal).TabIndex = 49;
		((BaseEdit)this.txtTotal).TabStop = false;
		SpinEdit val2 = this.txtEfectivo;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).Location = new System.Drawing.Point(16, 84);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).Name = "txtEfectivo";
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f);
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtEfectivo.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItem)this.txtEfectivo.Properties).DisplayFormat.FormatString = "c";
		((RepositoryItem)this.txtEfectivo.Properties).DisplayFormat.FormatType = (FormatType)1;
		((RepositoryItemTextEdit)this.txtEfectivo.Properties).Mask.EditMask = "c";
		((RepositoryItem)this.txtEfectivo.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtEfectivo).Size = new System.Drawing.Size(165, 26);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).TabIndex = 51;
		((BaseEdit)this.txtEfectivo).TabStop = false;
		this.label2.AutoSize = true;
		this.label2.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label2.Location = new System.Drawing.Point(12, 61);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(66, 20);
		this.label2.TabIndex = 50;
		this.label2.Text = "Efectivo";
		SpinEdit val3 = this.txtTransferencia;
		bits = new int[4];
		((BaseEdit)val3).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).Location = new System.Drawing.Point(187, 84);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).Name = "txtTransferencia";
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f);
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtTransferencia.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItem)this.txtTransferencia.Properties).DisplayFormat.FormatString = "c";
		((RepositoryItem)this.txtTransferencia.Properties).DisplayFormat.FormatType = (FormatType)1;
		((RepositoryItemTextEdit)this.txtTransferencia.Properties).Mask.EditMask = "c";
		((RepositoryItem)this.txtTransferencia.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtTransferencia).Size = new System.Drawing.Size(165, 26);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).TabIndex = 53;
		((BaseEdit)this.txtTransferencia).TabStop = false;
		this.label3.AutoSize = true;
		this.label3.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label3.Location = new System.Drawing.Point(183, 61);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(114, 20);
		this.label3.TabIndex = 52;
		this.label3.Text = "Transferencias";
		this.label4.AutoSize = true;
		this.label4.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label4.Location = new System.Drawing.Point(12, 152);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(59, 20);
		this.label4.TabIndex = 54;
		this.label4.Text = "Detalle";
		this.bDetalleTransferencias.Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.bDetalleTransferencias.Location = new System.Drawing.Point(358, 82);
		this.bDetalleTransferencias.Name = "bDetalleTransferencias";
		this.bDetalleTransferencias.Size = new System.Drawing.Size(112, 29);
		this.bDetalleTransferencias.TabIndex = 56;
		this.bDetalleTransferencias.Text = "Detalle";
		this.bDetalleTransferencias.UseVisualStyleBackColor = true;
		this.bDetalleTransferencias.Click += new System.EventHandler(this.bDetalleTransferencias_Click);
		this.bVales.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bVales.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bVales.Image = OptimaVentas.Properties.Resources.FontHS;
		this.bVales.ImageAlign = System.Drawing.ContentAlignment.BottomRight;
		this.bVales.Location = new System.Drawing.Point(760, 74);
		this.bVales.Name = "bVales";
		this.bVales.Size = new System.Drawing.Size(115, 63);
		this.bVales.TabIndex = 60;
		this.bVales.TabStop = false;
		this.bVales.Text = "Vales";
		this.bVales.TextAlign = System.Drawing.ContentAlignment.TopLeft;
		this.bVales.UseVisualStyleBackColor = true;
		this.bVales.Click += new System.EventHandler(this.bVales_Click);
		this.bArqueo.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bArqueo.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bArqueo.Image = OptimaVentas.Properties.Resources.desgloce;
		this.bArqueo.ImageAlign = System.Drawing.ContentAlignment.BottomRight;
		this.bArqueo.Location = new System.Drawing.Point(881, 74);
		this.bArqueo.Name = "bArqueo";
		this.bArqueo.Size = new System.Drawing.Size(115, 63);
		this.bArqueo.TabIndex = 59;
		this.bArqueo.TabStop = false;
		this.bArqueo.Text = "Arqueo";
		this.bArqueo.TextAlign = System.Drawing.ContentAlignment.TopLeft;
		this.bArqueo.UseVisualStyleBackColor = true;
		this.bArqueo.Click += new System.EventHandler(this.bArqueo_Click);
		this.bInventario.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bInventario.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bInventario.Image = OptimaVentas.Properties.Resources.caja;
		this.bInventario.ImageAlign = System.Drawing.ContentAlignment.BottomRight;
		this.bInventario.Location = new System.Drawing.Point(639, 74);
		this.bInventario.Name = "bInventario";
		this.bInventario.Size = new System.Drawing.Size(115, 63);
		this.bInventario.TabIndex = 64;
		this.bInventario.TabStop = false;
		this.bInventario.Text = "Inventario";
		this.bInventario.TextAlign = System.Drawing.ContentAlignment.TopLeft;
		this.bInventario.UseVisualStyleBackColor = true;
		this.bInventario.Visible = false;
		this.bInventario.Click += new System.EventHandler(this.bInventario_Click);
		((System.Windows.Forms.Control)(object)this.gridControl1).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.gridControl1).Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(12, 175);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 542);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 65;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.gridView1.Appearance.FocusedRow.Font = new System.Drawing.Font("Tahoma", 12f);
		this.gridView1.Appearance.FocusedRow.Options.UseFont = true;
		this.gridView1.Appearance.FooterPanel.Font = new System.Drawing.Font("Tahoma", 12f, System.Drawing.FontStyle.Bold);
		this.gridView1.Appearance.FooterPanel.Options.UseFont = true;
		this.gridView1.Appearance.GroupFooter.Font = new System.Drawing.Font("Tahoma", 12f);
		this.gridView1.Appearance.GroupFooter.Options.UseFont = true;
		this.gridView1.Appearance.GroupRow.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.Appearance.GroupRow.Options.UseFont = true;
		this.gridView1.Appearance.HeaderPanel.Font = new System.Drawing.Font("Tahoma", 12f);
		this.gridView1.Appearance.HeaderPanel.Options.UseFont = true;
		this.gridView1.Appearance.Preview.Font = new System.Drawing.Font("Tahoma", 12f);
		this.gridView1.Appearance.Preview.Options.UseFont = true;
		this.gridView1.Appearance.Row.Font = new System.Drawing.Font("Tahoma", 12f);
		this.gridView1.Appearance.Row.Options.UseFont = true;
		this.gridView1.AppearancePrint.FooterPanel.Font = new System.Drawing.Font("Tahoma", 10f);
		this.gridView1.AppearancePrint.FooterPanel.Options.UseFont = true;
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsPrint.UsePrintStyles = true;
		this.gridView1.OptionsView.ShowFooter = true;
		this.gridView1.OptionsView.ShowGroupPanel = false;
		this.button1.Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.button1.Location = new System.Drawing.Point(358, 117);
		this.button1.Name = "button1";
		this.button1.Size = new System.Drawing.Size(112, 29);
		this.button1.TabIndex = 66;
		this.button1.Text = "Devoluciones";
		this.button1.UseVisualStyleBackColor = true;
		this.button1.Click += new System.EventHandler(this.button1_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(1008, 729);
		base.Controls.Add(this.button1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Controls.Add(this.bInventario);
		base.Controls.Add(this.bVales);
		base.Controls.Add(this.bArqueo);
		base.Controls.Add(this.bDetalleTransferencias);
		base.Controls.Add(this.label4);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTransferencia);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtEfectivo);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTotal);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.bImprimir);
		base.Name = "CuadreCaja";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Cuadre de Caja";
		base.WindowState = System.Windows.Forms.FormWindowState.Maximized;
		base.Load += new System.EventHandler(this.CuadreCaja_Load);
		((System.ComponentModel.ISupportInitialize)this.txtTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtEfectivo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtTransferencia.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
