# oo7-overlay

[English](README.en.md)

Gentoo-оверлей с `app-crypt/oo7` (`~amd64`). Всегда устанавливаются `oo7-daemon`, `oo7-daemon-login` и `oo7-cli`. Используется штатный Rust crypto backend upstream; включённая upstream поддержка импорта KWallet не запускает миграцию. Git/Cargo credential helpers и OpenRC integration не упакованы.

<!-- oo7-versions:start -->
| Пакет | Назначение |
| --- | --- |
| `app-crypt/oo7-0.7.3` | Текущий стабильный релиз |
<!-- oo7-versions:end -->

## Подключение и установка

Только в отдельном Gentoo-окружении для приёмки: добавьте локальный checkout как репозиторий в `repos.conf`, указав `[oo7-overlay]`, `location = /путь/к/oo7-overlay` и `masters = gentoo`. Разрешите `~amd64` для `=app-crypt/oo7-X.Y.Z::oo7-overlay`. Подставьте выбранную версию вместо `X.Y.Z`. `emerge --pretend --verbose =app-crypt/oo7-X.Y.Z::oo7-overlay` покажет план без установки. В тестовом окружении `emerge --ask =app-crypt/oo7-X.Y.Z::oo7-overlay` установит пакет после подтверждения.

| USE | Действие |
| --- | --- |
| `pam` (по умолчанию) | Устанавливает `pam_oo7.so` в каталог PAM Gentoo; helper находится в `/usr/libexec`. PAM-конфигурацию не меняет. |
| `systemd` | Устанавливает пользовательский unit daemon и upstream D-Bus alias systemd. Не включает unit. |
| `portal` (по умолчанию выключен) | Добавляет `oo7-portal`, descriptor и отдельный D-Bus service для backend. Требует `systemd`. Включать только для тестирования: после установки среда рабочего стола может выбрать backend по правилам XDG Desktop Portal. |
| `test`, `debug` | Разрешают тесты Portage и сборку debug соответственно. |

## Установка не означает активацию

Пакет не меняет владельца `org.freedesktop.secrets`, не добавляет для него D-Bus activation file и не правит PAM, `portals.conf` или настройки сессии. GNOME Keyring остаётся установленным. Не запускайте oo7 как Secret Service рядом с действующим провайдером; порядок переключения и отката будет проверен отдельно на тестовой сессии с фиктивными данными. Сборка не подтверждает совместимость с реальным логином, разблокировкой и порталом.

## Сопровождение

Релизная автоматизация следует [Gentoo Overlay Standard v0.5](https://github.com/vovanbl411/gentoo-overlay-standard/blob/5a471980b05a351bf57b7b60e6ebf0b2a8aa46c8/STANDARD.md). Только официальные стабильные релизы `X.Y.Z`; хранится до двух принятых версий. Crates скачиваются с crates.io по отдельности и сверяются с неизменённым upstream `Cargo.lock`. Discover → Prepare → Publish создаёт Draft PR, а приёмку и слияние выполняет владелец. См. [запуск и восстановление](docs/AUTOMATION.md) и [проверки](docs/CI_AND_SECURITY.md).

[Результаты Stage 2](CHECKPOINT.md).
