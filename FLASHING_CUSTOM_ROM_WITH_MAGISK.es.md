# Flashear la ROM personalizada con Magisk — de fábrica a rooteada (RG3205W)

[🇺🇸 English version](./FLASHING_CUSTOM_ROM_WITH_MAGISK.en.md)

Una guía completa y verificada para llevar un **Movistar Home `RG3205W` de fábrica** a la
ROM personalizada de la comunidad con **Magisk** de raíz, incluido cómo fabricar el cable
improvisado JST-USB necesario en las unidades **`Rev5`** (las que no traen conector USB soldado).

> [!CAUTION]
> Todo lo que se explica aquí **anula tu garantía**, puede violar tu contrato de servicio y
> conlleva un pequeño riesgo de poner el dispositivo inservible ("brick"). Continúa
> enteramente bajo tu propio riesgo.
>
> Solo debes tocar las particiones `boot`, `recovery`, `system` y `vendor`, así como los
> borrados de `userdata`/`cache`. **NO flashees, borres ni escribas NUNCA** las demás
> particiones, sobre todo `persist`, `oem`, `modemst1`, `modemst2`, `fsg` — contienen datos
> exclusivos del dispositivo (direcciones MAC, IMEI, calibración de RF) y destruirlas no tiene
> vuelta atrás.

---

## 1. Identifica tu dispositivo y su revisión de hardware

Mira la etiqueta adhesiva de la parte inferior. Aquí solo se cubre la **`RG3205W`**
(Qualcomm Snapdragon 625, Android 8.1.0, kernel 3.18.71-perf, **userspace de 32 bits armv7l**).
La `IGW-5000A2BKMP-I v2` (Intel x86) es una máquina completamente distinta.

Hay dos revisiones de placa RG3205W, y **la única forma fiable de distinguirlas es abrir el
dispositivo** y mirar la placa:

| Revisión | Conector USB | Lo que necesitas |
| --- | --- | --- |
| **Rev4** | USB Tipo-C hembra **soldado en la placa** | Un cable USB-A ↔ USB-C normal |
| **Rev5** (la más común) | Conector USB Tipo-C **sin soldar** | Un cable JST-PH2.0 improvisado (más abajo) |

### Desmontaje

Desencaja los **10 cierres** de los bordes del panel trasero (con cuidado de no romperlos),
luego retira los **8 tornillos** bajo el panel y los **4 tornillos** ocultos bajo la tira de
goma negra de la parte inferior del dispositivo.

---

## 2. Rev5: el cable JST USB improvisado

En las placas Rev5 hay un **conector hembra blanco de 4 pines JST-PH2.0 marcado `J4902`** junto
al hueco vacío del USB Tipo-C. Está cableado a las cuatro señales USB 2.0:

| Pin (de izquierda a derecha) | Señal |
| --- | --- |
| 1 | `D-` |
| 2 | `D+` |
| 3 | `GND` |
| 4 | `+5V` |

Fabrica un cable con un **enchufe macho JST-PH2.0**, o con un **cabezal hembra de pines de 4
posiciones con paso de 2.0 mm**, y lleva `D+`, `D-`, `GND` (y opcionalmente `+5V`) hasta un
conector USB o directamente a tu PC (por ejemplo, mediante un breakout USB). No se requiere
soldar nada sobre la placa.

> [!TIP]
> La conexión improvisada es mecánicamente frágil. Espera tener que **recolocar el cable** tras
> cada ciclo de encendido / reinicio — es habitual que los pines de datos pierdan el contacto
> durante un reinicio. Si el PC deja de ver el dispositivo, recoloca primero un extremo.

### Qué enumera el dispositivo como (y qué significa)

Conocer las identidades USB esperadas te ahorrará mucha confusión:

| Estado del dispositivo | ID USB | Descripción |
| --- | --- | --- |
| Apagado / cargando | `05c6:f000` | Dispositivo de almacenamiento masivo **"File-Stor Gadget"** de 0 bytes (gadget de bootrom/carga). |
| En **fastboot** | `18d1:d00d` | Fastboot de Android (`fastboot devices` lo ve). |
| Arrancado en Android | *(nada)* | La depuración USB está desactivada; un dispositivo arrancado **no** se enumera. |

> [!WARNING]
> El ID `05c6:f000` a veces se etiqueta mal como "TA-1004 [Nokia 8]" por
> `/usr/share/hwdata/usb.ids` en Linux — es el gadget de bootrom de Askey, **no** un Nokia y
> **no** es modo EDL. Se presenta como clase Mass Storage USB (SCSI bulk-only), así que la
> herramienta `edl` de B.Kerler fallará con *"Couldn't find CDC interface"* contra él.
>
> No esperes que `adb` funcione por cable una vez que el dispositivo haya arrancado a Android —
> esta ROM está des-bloateada, la app de Ajustes se cae al abrir "Opciones de desarrollador" y
> la depuración USB no está activada. El acceso root por red se cubre en [§9](#9-acceso-root).

---

## 3. Herramientas en el PC

Instala las [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools)
en tu PC. No se requiere ser root/administrador.

En Linux, da acceso al dispositivo a tu usuario para no necesitar `sudo` en cada comando. Crea
`/etc/udev/rules.d/51-movistar-home.rules`:

```udev
SUBSYSTEM=="usb", ATTR{idVendor}=="05c6", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="18d1", ATTR{idProduct}=="d00d", MODE="0666"
```

luego recarga udev (`sudo udevadm control --reload && sudo udevadm trigger`) o simplemente
vuelve a enchufar el cable. Si omites la regla, quizá necesites `sudo chmod 666 /dev/bus/usb/<bus>/<dev>`
para cada nodo USB nuevo.

---

## 4. Entrar en fastboot y verificar el dispositivo

1. Apaga el dispositivo.
2. Mantén pulsados **Volumen+ y Volumen−** (parte superior del dispositivo) **y** el **botón de
   encendido** (el botón blanco junto a la toma de corriente de la parte trasera) hasta que
   aparezca el logo azul de Movistar y se desvanezca a una pantalla negra (con una ligera
   retroiluminación), entonces **suelta todos los botones inmediatamente**.
3. Vuelve a mantener **encendido** y pulsa **Volumen+** una vez — aparece el menú de recovery
   (navega con los botones de volumen, selecciona con encendido).
4. Selecciona **"Reboot to bootloader"**.

Verifica que el PC lo ve (recoloca el cable JST si no):

```sh
fastboot devices
# 82e075a	fastboot
```

Comprueba la identidad y el estado del dispositivo:

```sh
fastboot getvar all
```

Espera como mínimo:

```
(bootloader) variant:Dragon eMMC
(bootloader) unlocked:yes
(bootloader) secure:no
(bootloader) serialno:<tu serial>
```

`variant:Dragon eMMC` confirma que es la placa MSM8953 (Dragon) — una huella segura para este
modelo. `serialno` está impreso en la etiqueta inferior.

---

## 5. Desbloquear el bootloader (solo dispositivos de fábrica)

Si `getvar all` ya muestra `unlocked:yes`, omite este paso.

```sh
fastboot flashing unlock     # si es compatible
fastboot oem unlock
```

> [!WARNING]
> Desbloquear **borra todos los datos de usuario** del dispositivo. Hazlo antes de haber
> acumulado nada que valga la pena conservar.

---

## 6. Descargar y verificar la ROM personalizada

La ROM personalizada se publica en la página de [GitHub Releases](https://github.com/zry98/movistar-home-hacks/releases).
Descarga:

- `RG3205W-ES_g1.0_RG3205W3.7.0_202209282206-custom-94e444e.zip`
- `SHA256SUMS.txt` de la misma versión

Verifica cada archivo antes de flashear — las sumas oficiales:

```
4fc71d437477f9dbf69debdd4ae9af2ff13830e4f747e67ed3abff136a9fa9d4  boot.bin
8d9c354381d5d8c4c90a7fa44ddcbee6a5b5087b64128f375982f53b877b9f7d  boot-magisked.bin
519626fcedea8a6df2bca4ef732ad1dc9ab6bc731bd7e65f52a9f88d949a4c21  system.bin
39942bd9e5d95d1959a8c90e68ef5b6c25883c4baf41b8ab0ea5e9c87c2efb09  vendor.bin
```

```sh
unzip RG3205W-ES_g1.0_RG3205W3.7.0_202209282206-custom-94e444e.zip
sha256sum -c SHA256SUMS.txt
```

Qué contiene:

| Archivo | Propósito |
| --- | --- |
| `system.bin` | Partición de sistema personalizada (des-bloateada), 2.5 GiB |
| `vendor.bin` | Partición vendor |
| `boot-magisked.bin` | **Imagen de boot pre-parcheada con Magisk** — flashea esta para root |
| `boot.bin` | Imagen de boot sin root de la misma compilación (para quitar root o como respaldo) |

> [!IMPORTANT]
> En un dispositivo **de fábrica** debes flashear `system`, `vendor` **y** `boot` **como un
> conjunto**. Una imagen de boot personalizada flasheada sobre un dispositivo que aún corre el
> **sistema de fábrica** se quedará colgada en el logo azul de Movistar (desajuste
> boot/sistema — verity y expectativas de init difieren). Esta es la causa única más común de
> "lo flasheé y no arranca".
>
> (Recomendado) Antes de sobrescribir algo en un dispositivo cuyo estado actual quieras
> conservar, haz una copia de la partición `boot` existente: `fastboot fetch boot boot-backup.bin`
> (disponible en platform-tools ≥ 34).

---

## 7. Flashear la ROM personalizada

Con el dispositivo en fastboot:

```sh
fastboot flash vendor vendor.bin
fastboot flash system system.bin
fastboot flash boot boot-magisked.bin
```

`fastboot` divide automáticamente el `system.bin` de 2.5 GiB en fragmentos
(`Sending sparse 'system' 1/3 ...`), así que la imagen ext4 cruda sirve tal cual. Deja un par
de minutos para la escritura del sistema.

> Si flasheaste `boot.bin` y quieres Magisk más tarde, ver [§8 / §9] — puedes volver a
> flashear `boot-magisked.bin` encima cuando quieras; solo reemplaza la partición boot.

---

## 8. Formateo y primer arranque

1. `fastboot reboot` y vuelve a recovery (ver §4).
2. En recovery selecciona **"Wipe data/factory reset"** (formatea `userdata`), luego
   **"Wipe cache partition"**.
3. Selecciona **"Reboot system now"**.

El primer arranque tras un flasheo completo tarda más de lo normal (Magisk hace su
configuración inicial de `/data`). Ten paciencia hasta un par de minutos.

### Verificar Magisk

Tras que aparezca el launcher:

1. Abre la app de **Magisk** desde el launcher (el stub de Magisk se instala solo en el primer
   arranque).
2. La tarjeta principal debe mostrar **Magisk <versión> — Instalado** (p. ej. 30.7).
3. Para confirmar root de extremo a extremo, instala cualquier app que pida superusuario (un
   emulador de terminal, un comprobador de root, etc.); la app de Magisk debe mostrar el
   **cuadro de diálogo de concesión** — pulsa **Permitir**.

Si alguna vez necesitas quitar el root, solo haz `fastboot flash boot boot.bin`.

---

## 9. Acceso root (shell por red, experimental)

La ROM des-bloateada no tiene depuración USB que funcione: la app de Ajustes se cae en
"Opciones de desarrollador", y como el `default.prop` del ramdisk es un symlink colgante a
`/system/etc/prop.default`, el `persist.sys.usb.config=adb` de la ROM **nunca se carga**, así
que adbd nunca arranca y el dispositivo nunca se enumera por USB mientras está encendido.

La comunidad está trabajando en dos enfoques (ambos requieren reconstruir la imagen de boot —
ver los scripts de `tools/`):

- **Imagen de boot insecure-adb** — reemplaza el symlink del `default.prop` del ramdisk por un
  archivo real (`ro.adb.secure=0`, `ro.debuggable=1`) y añade un bloque
  `on property:sys.boot_completed=1` a `init.rc` que establece `service.adb.tcp.port 5555` y
  `start adbd`. Conéctate con `adb connect <ip-del-dispositivo>:5555`.
  - Problemas conocidos: **no** hagas `setprop persist.sys.usb.config adb` tarde en el arranque
    — reconfigurar el gadget USB con el cable enchufado puede causar un reset por watchdog que
    lleva al dispositivo a un bootloop.
  - La línea de servicio estándar de adbd solicita `--root_seclabel=u:r:su:s0`, un dominio que
    puede no existir en el sepolicy de esta ROM; espera necesitar `androidboot.selinux=permissive`
    en la cmdline de boot.
- **Dropbear-en-boot** — hornea un `dropbear` estático armv7 en el ramdisk y lo arranca desde
  `init.rc`, dando SSH directamente (autenticación por contraseña vía un `/etc/passwd` +
  `/etc/shadow` incrustados).

> [!WARNING]
> Las claves de host de dropbear y los archivos de cuenta `passwd`/`shadow` que este repo
> incluía antes están **eliminados a propósito** — son secretos por imagen y nunca deben estar
> bajo control de versiones. `tools/build_dropbear.py` los regenera automáticamente si faltan.
> Antes de ejecutarlo, define la contraseña de `root` que quieras incrustar en la imagen:
>
> ```sh
> DROPBEAR_ROOT_PASSWORD='tu-contraseña-root' python3 tools/build_dropbear.py
> ```
>
> El script escribe sus archivos generados en `dropbear-cfg/` (`dropbear_rsa_host_key`,
> `dropbear_ed25519_host_key`, además de `passwd`/`shadow`/`group`) — que está en el git-ignore —
> y los incrusta en `boot-dropbear-shell.img`. Si prefieres crearlos a mano en lugar de dejar
> que el script lo haga:
>
> ```sh
> ssh-keygen -t ed25519 -N '' -f dropbear-cfg/dropbear_ed25519_host_key
> ssh-keygen -t rsa      -N '' -f dropbear-cfg/dropbear_rsa_host_key
> printf 'root:%s:19000:0:99999:7:::\n' "$(openssl passwd -6)" > dropbear-cfg/shadow
> ```
>
> `dropbear` (2024.x) lee directamente las claves en formato OpenSSH producidas por
> `ssh-keygen`, y el hash de contraseña de `openssl passwd -6` es una entrada estándar
> SHA-512 crypt. Cambia la contraseña; no flashees una imagen que aún tenga las generadas
> arriba sin definir la tuya propia.

Si consigues un shell root por cualquiera de las dos vías, el binario `su` de Magisk está en
la ubicación habitual (`/data/adb/magisk`), y cualquier persistencia debería vivir en
`/data/adb/service.d/`.

> La guía más segura y actualizada es siempre el
> [grupo de Telegram](https://t.me/movistar_home_hacking) — si encuentras algo que funcione,
> por favor contribúyelo de vuelta.

---

## 10. Solución de problemas

| Síntoma | Causa probable / arreglo |
| --- | --- |
| Nada en USB en ningún estado | Cable descolocado — **recoloca el cable JST** en un extremo. |
| Aparece `05c6:f000` apagado, pero `edl` dice *"Couldn't find CDC interface"* | Ese es el gadget de carga, **no EDL**. O entra en EDL real (corto D+/GND) o usa fastboot. |
| Fastboot flashea bien pero el dispositivo se cuelga en el logo azul de Movistar | Imagen de boot personalizada sobre **sistema de fábrica**. Flashea el conjunto completo de la ROM personalizada (§7). |
| `adb devices` vacío mientras está encendido en Android | Es lo esperado — la depuración USB está desactivada/rota en esta ROM. Ver §9. |
| Bootloop tras editar `init.rc` | Un `setprop persist.sys.usb.config` tarde en el arranque puede aterrar la pila USB; elimínalo y vuelve a flashear `boot.bin`/`boot-magisked.bin`. |
| Primer arranque atascado más de ~2 min | Dale más tiempo (Magisk post-fs-data). Si nunca avanza, vuelve a flashear y a borrar los datos. |

### EDL (opcional, para copias de seguridad completas)

Para volcar toda la eMMC antes de modificar (buena práctica si consigues entrar):

1. Cortocircuita los pines USB **`D+` y `GND`** mientras conectas la alimentación, mantén ~3 s,
   suelta. (Rev4: cortocircuita los pines 3 y 6 del cabezal `J4902` de 6 pines.)
2. Usa [edl](https://github.com/bkerler/edl) con el
   [`firehose.mbn`](RG3205W/firehose.mbn) proporcionado (SHA256
   `0e03a8189b7451d1bb81d6fb10efbcefd399623edcb015af45008eedf8fd1298`):
   `edl rl dumps --skip=userdata --genxml`.

> [!NOTE]
> En la práctica, entrar en EDL ha resultado poco fiable en algunas unidades — se ha observado
> que el cortocircuito D+/GND solo produce el gadget de carga en lugar de Sahara/EDL. Si EDL no
> se activa, **fastboot es totalmente suficiente** para el flujo stock → ROM personalizada +
> Magisk de esta guía.

---

## Resumen de todo el flujo

```
identifica Rev4/Rev5
  → (Rev5) fabrica el cable JST-PH2.0 desde J4902: D- D+ GND +5V
  → desmonta, enchufa el cable al PC
  → fastboot devices  (combo de recovery: Vol±+Poder → "Reboot to bootloader")
  → fastboot getvar all  (espera Dragon eMMC, unlocked)
  → desbloquea el bootloader    (solo de fábrica, borra datos)
  → descarga + sha256sum -c los archivos de la ROM
  → fastboot flash vendor/system/boot-magisked
  → recovery: wipe data + cache
  → reboot → verifica la app de Magisk "Instalado"
  → disfruta del root (experimental: adb-por-red o dropbear para un shell)
```
