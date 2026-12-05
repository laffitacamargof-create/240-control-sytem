# Notas de recuperación del código fuente

- El archivo Program.cs del paquete original estaba vacío. Se añadió un punto de entrada mínimo que muestra Acceso y abre Form1 tras autenticación. Esta pieza está reconstruida a partir de las referencias existentes, no es el archivo original.
- RedCajas.cs y TasaCambio.cs estaban vacíos en el paquete original. Sus formularios y lógica no se inventaron; la compilación completa requiere recuperar esas implementaciones.
- El proyecto referencia DevExpress 11.1.4.0, Interop.Word y SharpZipLib. Los ensamblados comerciales no están incluidos.
- Por estas razones, el código fuente recuperado está organizado y parcialmente restaurado, pero no debe presentarse como compilación íntegra y verificada.
