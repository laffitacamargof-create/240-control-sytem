using System;
using System.IO;
using ICSharpCode.SharpZipLib.Zip;

namespace OptimaVentas;

internal class Utilidades
{
	public static void ZipFile(string fichero, string ficheroZip)
	{
		//IL_0008: Unknown result type (might be due to invalid IL or missing references)
		//IL_000e: Expected Obj, but got Unknown
		//IL_0049: Unknown result type (might be due to invalid IL or missing references)
		//IL_004f: Expected Obj, but got Unknown
		try
		{
			ZipEntry val = new ZipEntry(Path.GetFileName(fichero));
			FileInfo fileInfo = new FileInfo(fichero);
			val.ExternalFileAttributes = (int)fileInfo.Attributes;
			val.DateTime = fileInfo.LastWriteTime;
			val.Size = fileInfo.Length;
			FileStream fileStream = File.OpenRead(fichero);
			ZipOutputStream val2 = new ZipOutputStream((Stream)File.Create(ficheroZip));
			val2.PutNextEntry(val);
			byte[] array = new byte[val.Size];
			int num = 0;
			do
			{
				num = fileStream.Read(array, 0, array.Length);
				if (num > 0)
				{
					((Stream)(object)val2).Write(array, 0, num);
				}
			}
			while (num == 0);
			((Stream)(object)val2).Close();
			fileStream.Close();
		}
		catch (Exception ex)
		{
			throw new Exception(ex.Message);
		}
	}

	public static void UnZipFile(string ficheroZip, string fichero)
	{
		//IL_0008: Unknown result type (might be due to invalid IL or missing references)
		//IL_000e: Expected Obj, but got Unknown
		try
		{
			ZipInputStream val = new ZipInputStream((Stream)File.OpenRead(ficheroZip));
			ZipEntry nextEntry = val.GetNextEntry();
			FileStream fileStream = File.Create(fichero);
			int num = 2048;
			byte[] buffer = new byte[2048];
			while (true)
			{
				bool flag = true;
				num = ((Stream)(object)val).Read(buffer, 0, num);
				if (num > 0)
				{
					fileStream.Write(buffer, 0, num);
					continue;
				}
				break;
			}
			((Stream)(object)val).Close();
			fileStream.Close();
		}
		catch (Exception ex)
		{
			throw new Exception(ex.Message);
		}
	}
}
