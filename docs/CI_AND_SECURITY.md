# CI и проверки

[English](CI_AND_SECURITY.en.md)

[CI](../.github/workflows/ci.yml) на PR и push в `main` синхронизирует master `gentoo` и запускает `pkgcheck scan --profile default/linux/amd64/23.0 --exit`. CI не имеет прав записи; checkout не сохраняет credentials. Dependabot предлагает обновления закреплённых Actions. Watcher, updater и publish workflow не используются при ручной модели обновлений.

Перед принятием владелец сверяет diff, CI и результаты локальных проверок точной версии. В отдельном Gentoo-окружении проверьте `emerge --pretend`, подготовьте distfiles по Manifest, отключите сеть и запустите `ebuild app-crypt/oo7/oo7-0.7.3.ebuild install` с `USE="pam portal systemd test"` и `FEATURES=test`. Команда собирает и помещает файлы в staging image, не выполняя merge. Сверьте пути, ссылки, файлы совместной установки и неизменность `Cargo.lock`. При сбое CI изучите лог шага `Run pkgcheck`; успешный повтор не заменяет проверку изменившегося кандидата.

Интеграционные проверки выполняются отдельно с тестовыми данными: запуск без GNOME и явная активация ([#603](https://github.com/linux-credentials/oo7/issues/603)), поиск в заблокированной коллекции через libsecret ([#614](https://github.com/linux-credentials/oo7/issues/614)), порядок PAM/daemon при входе через TTY и позднем создании сокета ([#721](https://github.com/linux-credentials/oo7/issues/721)). Не используйте D-Bus, PAM и секреты действующей сессии. Отдельно проверяйте выбор portal backend и отсутствие переключения провайдера при одной лишь установке.
