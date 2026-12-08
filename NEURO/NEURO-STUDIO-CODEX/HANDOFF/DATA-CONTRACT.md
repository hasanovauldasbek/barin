# Контракт данных и проект 6.1

Фактическая 6.0.1: `source/unified-core.js` — U6, `neuro.unified.backup.v1`, entries — key→сырая строка. До 512 ключей, сериализованный UTF-8 максимум 30 МиБ. `neuro-recovery-601` — служебный rollback marker, не тренировочное событие. `unified_store.py`: `unified_revisions`, `unified_blobs`, `unified_entries`, SHA-256, CAS, транзакции. SQLite пока хранит снимки, а не каждое событие. `backup_db.py` — Online Backup, integrity/foreign keys/hash. Старые API и журналы сохраняются. В браузере миграция требует закрыть другие вкладки. Реальная атомарность localStorage и установка PWA не доказаны.

Проект 6.1 для уточнения после аудита: добавить versioned migrations, таблицы `event_sources`, `training_events`, `migration_runs`, `migration_rejects`, `event_operations` (названия предлагаемые). Хранить provenance: raw hash, legacy key, исходный ID/индекс, версия протокола, тип, domain, время (null если неизвестно), payload, единицы и raw scores. Черновики, настройки, план и карты не считать ответами без подтверждённой семантики. Не удалять существующие таблицы.

Исторический ID — из устойчивого ID источника или документированного сопоставления; если устойчивого ключа нет, не дедуплицировать догадками и не смешивать одинаковые ответы разных попыток. Для новых операций UUID; повтор того же ID с другим payload — конфликт. Dry-run, транзакционный apply на копии, сверка количества и исходных хэшей. Неизвестные записи архивировать с ошибкой, не терять. Offline outbox, явный ACK, retry, CAS, конфликт → экспорт/предпросмотр, а не автоматическая перезапись. Сохранить JSON и автономный режим. Метрики только по определённым протоколам (correct/omission/time/confidence/Brier); не создавать IQ или универсальный рейтинг из несопоставимых шкал.

## Ключи фактического реестра
- `neuro-studio-v5`
- `neuro-studio-v5-session`
- `neuro-studio-v5-lab`
- `neuro-studio-v5-interface`
- `neuro-studio-v5-decision-draft`
- `neuro-studio-v5-professional-draft`
- `neuro-studio-v5-professional-workbench`
- `neuro-studio-v5-professional-tools`
- `neuro-studio-v5-creative-v1`
- `neuro-studio-v5-meta-v1`
- `neuro-studio-v5-divergent-v1`
- `neuro-studio-v5-visual-creative-v1`
- `neuro-studio-v5-inventive-v1`
- `neuro-studio-v5-mastery-v1`
- `neuro-studio-v5-systems-v1`
- `neuro-studio-v5-strategy-v1`
- `neuro-studio-v5-abstract-v1`
- `neuro-studio-v5-verbal-v1`
- `neuro-studio-v5-verbal-maps-v1`
- `neuro-studio-v5-numerical-v1`
- `neuro-studio-v5-numerical-studio-v1`
- `neuro-studio-v5-executive-v1`
- `neuro-studio-v5-learning-524-v1`
- `neuro-studio-v5-complex-525-v1`
- `neuro-studio-v5-assessment-526-v1`
- `neuro-unified-v1`
