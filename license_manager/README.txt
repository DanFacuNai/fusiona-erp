FUSIONA - GENERADOR LOCAL DE LICENCIAS

El generador emite archivos .fusionalic firmados con Ed25519. La clave
privada es cifrada con contraseña y se guarda fuera del repositorio, por
defecto en %LOCALAPPDATA%\FUSIONA\License Manager. La clave pública se
guarda en app\keys\license_public_key.pem y debe viajar dentro de cada
beta que vaya a validar licencias.

CONFIGURACION INICIAL (UNA SOLA VEZ)
1. Desde la raíz del proyecto, ejecutar:
   python -m license_manager init-key
2. Elegir y guardar una contraseña robusta. No pasarla como argumento de
   consola, no pegarla en el chat y no guardarla en el repositorio.
3. Respaldar la clave privada cifrada en un medio seguro y restringido.
   Si se pierde, no podrán emitirse licencias válidas para esa clave
   pública. Si se filtra, un tercero podría emitir licencias.
4. Construir y distribuir un beta que incluya
   app\keys\license_public_key.pem. La clave privada nunca forma parte del
   beta ni de un paquete de actualización.

EMITIR LICENCIA INTEGRAL PERPETUA
Desde la raíz del proyecto:
   python -m license_manager issue --installation-id FUSIONA-AR-A090C97E --plan INTEGRAL --perpetual --output LIC-INTEGRAL-A090C97E.fusionalic

EMITIR LICENCIA CON VENCIMIENTO
   python -m license_manager issue --installation-id FUSIONA-AR-A090C97E --plan INTEGRAL --expires 2027-12-31 --output LIC-INTEGRAL-A090C97E.fusionalic

El generador pide la contraseña de la clave privada y rechaza emitir si la
clave no corresponde a la clave pública incluida en el beta. Los archivos
de salida existentes no se sobrescriben.

APLICAR LA LICENCIA
En el beta, usar el botón "Aplicar" del panel superior de licencia y
seleccionar el archivo .fusionalic. El ID de instalación debe coincidir
exactamente con el ID de la licencia. Las licencias perpetuas usan una
firma que contiene perpetual=true y vigencia_hasta=null; requieren un beta
con el verificador actualizado y la clave pública correspondiente.

SEGURIDAD
- Mantener la clave privada fuera de Git, del instalador y del equipo
  betatester.
- No generar una clave nueva después de publicar betas con la clave
  pública actual: la nueva clave pública requeriría actualizar todos esos
  betas.
- La firma verifica autenticidad e integridad, pero no sustituye un
  servicio remoto de revocación para equipos sin conexión.
