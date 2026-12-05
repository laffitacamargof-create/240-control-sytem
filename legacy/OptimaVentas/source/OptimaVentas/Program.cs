using System;
using System.Windows.Forms;

namespace OptimaVentas
{
    internal static class Program
    {
        public static bool Admin = false;

        [STAThread]
        private static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            using (var acceso = new Acceso())
            {
                if (acceso.ShowDialog() == DialogResult.OK)
                {
                    Application.Run(new Form1());
                }
            }
        }
    }
}
