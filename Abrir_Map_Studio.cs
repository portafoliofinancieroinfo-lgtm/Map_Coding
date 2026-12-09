// Lanzador de Map_Studio. Compilar con:
//   %WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:winexe /out:"Abrir Map_Studio.exe" /reference:System.Windows.Forms.dll Abrir_Map_Studio.cs
using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Threading;
using System.Windows.Forms;

internal static class MapStudioLauncher
{
    private const string UrlBase = "http://127.0.0.1:8765";
    private const string UrlSalud = UrlBase + "/api/salud";

    [STAThread]
    private static void Main()
    {
        string raiz = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        // python.exe oculto (CreateNoWindow) y no pythonw.exe: pythonw no tiene stdout/stderr y uvicorn
        // falla al configurar sus logs ("Unable to configure formatter 'default'").
        string python = Path.Combine(raiz, ".venv", "Scripts", "python.exe");
        if (!File.Exists(python))
        {
            MessageBox.Show("No se encontro el entorno Python en:\n" + python, "Map_Studio",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }

        if (!EstaActivo())
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = python,
                Arguments = "-m uvicorn Api.servidor:app --host 127.0.0.1 --port 8765",
                WorkingDirectory = raiz,
                UseShellExecute = false,
                CreateNoWindow = true,
            });
            for (int i = 0; i < 60 && !EstaActivo(); i++) Thread.Sleep(500);
            if (!EstaActivo())
            {
                MessageBox.Show("El servidor de Map_Studio tardo demasiado en iniciar en " + UrlBase,
                    "Map_Studio", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
        }
        Process.Start(new ProcessStartInfo { FileName = UrlBase, UseShellExecute = true });
    }

    private static bool EstaActivo()
    {
        try
        {
            var peticion = (HttpWebRequest)WebRequest.Create(UrlSalud);
            peticion.Method = "GET";
            peticion.Timeout = 1000;
            peticion.Proxy = null;
            using (var respuesta = (HttpWebResponse)peticion.GetResponse())
                return respuesta.StatusCode == HttpStatusCode.OK;
        }
        catch (WebException) { return false; }
    }
}
