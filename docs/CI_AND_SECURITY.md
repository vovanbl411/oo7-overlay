# CI и проверки

[English](CI_AND_SECURITY.en.md)

## CI и граница полномочий

[CI](../.github/workflows/ci.yml) на PR и push в `main` проверяет политику оверлея, запускает Python unittest и синхронизирует master `gentoo` для `pkgcheck scan --profile default/linux/amd64/23.0 --exit`. CI, Discover и Prepare имеют права только на чтение; checkout не сохраняет credentials. Только Publish в доверенном контексте `main` может отправить ветку автоматизации и создать Draft PR. Dependabot предлагает обновления закреплённых Actions. GitHub требует одобрить запуск CI для PR, созданного с `GITHUB_TOKEN`: владелец нажимает **Approve workflows to run** в PR. Отсутствие результата CI не считается успехом.

## Приёмка

Владелец проверяет точный коммит PR, актуальность `main`, diff и успешный CI. Изолированный `emerge --pretend` в Prepare проверяет кандидата и версию для отката с `-pam -portal -systemd -test -debug` и `pam portal systemd test -debug`. Резолвер не подтверждает сборку. До слияния подготовьте distfiles по Manifest в отдельном Gentoo-окружении, отключите сеть и запустите `ebuild app-crypt/oo7/oo7-X.Y.Z.ebuild install` с `USE="pam portal systemd test -debug"` и `FEATURES=test`. Подтвердите офлайн-сборку и выполнение upstream-тестов, проверьте пути установки, ссылки, файлы совместной установки и неизменность `Cargo.lock`. Команда собирает staging image без merge. Запишите результаты для точной ревизии кандидата. При сбое изучите лог соответствующего шага; успешный повтор не заменяет проверку изменившегося кандидата.

## Интеграционные проверки

Интеграционные проверки выполняются отдельно с тестовыми данными: запуск без GNOME и явная активация ([#603](https://github.com/linux-credentials/oo7/issues/603)), поиск в заблокированной коллекции через libsecret ([#614](https://github.com/linux-credentials/oo7/issues/614)), порядок PAM/daemon при входе через TTY и позднем создании сокета ([#721](https://github.com/linux-credentials/oo7/issues/721)). Не используйте D-Bus, PAM и секреты действующей сессии. Отдельно проверяйте выбор portal backend и отсутствие переключения провайдера при одной лишь установке.
