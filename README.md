# oo7-overlay

[English](README.en.md)

Gentoo-оверлей с `app-crypt/oo7` 0.7.3 (`~amd64`). Всегда устанавливаются `oo7-daemon`, `oo7-daemon-login` и `oo7-cli`. Используется штатный Rust crypto backend upstream; включённая upstream поддержка импорта KWallet не запускает миграцию. Git/Cargo credential helpers и OpenRC integration не упакованы.

## Подключение и установка

Только в отдельном Gentoo-окружении для приёмки: добавьте локальный checkout как репозиторий в `repos.conf`, указав `[oo7-overlay]`, `location = /путь/к/oo7-overlay` и `masters = gentoo`. Разрешите `~amd64` для `=app-crypt/oo7-0.7.3::oo7-overlay`. `emerge --pretend --verbose =app-crypt/oo7-0.7.3::oo7-overlay` покажет план без установки. В тестовом окружении `emerge --ask =app-crypt/oo7-0.7.3::oo7-overlay` установит пакет после подтверждения.

| USE | Действие |
| --- | --- |
| `pam` (по умолчанию) | Устанавливает `pam_oo7.so` в каталог PAM Gentoo; helper находится в `/usr/libexec`. PAM-конфигурацию не меняет. |
| `systemd` | Устанавливает пользовательский unit daemon и upstream D-Bus alias systemd. Не включает unit. |
| `portal` (по умолчанию выключен) | Добавляет `oo7-portal`, descriptor и отдельный D-Bus service для backend. Требует `systemd`. Включать только для тестирования: после установки среда рабочего стола может выбрать backend по правилам XDG Desktop Portal. |
| `test`, `debug` | Разрешают тесты Portage и сборку debug соответственно. |

## Установка не означает активацию

Пакет не меняет владельца `org.freedesktop.secrets`, не добавляет для него D-Bus activation file и не правит PAM, `portals.conf` или настройки сессии. GNOME Keyring остаётся установленным. Не запускайте oo7 как Secret Service рядом с действующим провайдером; порядок переключения и отката будет проверен отдельно на тестовой сессии с фиктивными данными. Сборка не подтверждает совместимость с реальным логином, разблокировкой и порталом.

## Сопровождение

Релизы обновляются вручную по [Gentoo Overlay Standard v0.5](https://github.com/vovanbl411/gentoo-overlay-standard/blob/5a471980b05a351bf57b7b60e6ebf0b2a8aa46c8/STANDARD.md). Первоначально хранится один релиз. Для обновления выберите официальный стабильный тег, зафиксируйте SHA коммита, проверьте архив и извлеките точные версии crates из исходного `Cargo.lock` (штатный `pycargoebuild` или прямое чтение lockfile). Не меняйте lockfile. Сверьте SHA-256 crates с lockfile, обновите Manifest через `pkgdev manifest` и выполните [проверки](docs/CI_AND_SECURITY.md). При несовпадении источника или контрольной суммы остановитесь; используйте прежний проверенный ebuild и Manifest, не перезаписывайте хеши для обхода ошибки.

[Результаты Stage 2](CHECKPOINT.md).
