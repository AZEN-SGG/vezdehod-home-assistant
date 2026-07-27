# Проверенный контракт протокола

Этот документ фиксирует только ту часть внутреннего API, которая нужна
интеграции Home Assistant.

Источник проверки: Android-приложение «Вездеход» 2.5.3, build 48
(`ru.hukutoc2288.vezdehod`).

SHA-256 базового APK:

```text
9F088D452E5646AAB2C380BD08F59A576086D010503E16F9BE880A8D6B510E24
```

Базовый URL:

```text
https://lk.comendant24.ru/vezdehod/v1/
```

## Авторизация

Все параметры передаются в query string, в том числе для `POST`.

```text
POST auth
  auth_phone: string
  mobile_key: string
```

Запрашивает SMS.

```text
POST auth
  auth_phone: string
  sms_code: string
  mobile_key: string
```

Подтверждает SMS и регистрирует ключ устройства.

```text
POST check_auth
  auth_phone: string
  mobile_key: string
```

Проверяет существующую регистрацию.

В приложении `mobile_key` равен сохранённому Android ID. Интеграция генерирует
собственное случайное 16-символьное значение и регистрирует его через тот же
SMS-процесс.

Клиент приложения считает запросы `auth` и `check_auth` успешными по HTTP-коду
2xx. Реальный сервер возвращает для успешного подтверждения SMS обычный текст
`valid sms`, а для проверки регистрации — `success`. Интеграция принимает как
текстовые, так и JSON-ответы и проверяет сообщение, чтобы не принять ошибочный
ответ с успешным HTTP-кодом.

## КПУ

```text
GET get_facility
  auth_phone: string
  mobile_key: string
```

Модель ответа:

```json
{
  "total": 1,
  "list": [
    {
      "uid": 123,
      "open_url": "https://...",
      "home": "Адрес",
      "can_create_guest": true,
      "can_open": true,
      "state": "active",
      "description": "Въезд",
      "camera": "https://...",
      "guest_order_num": "123",
      "lon": 37.0,
      "lat": 55.0,
      "can_use_ble": false
    }
  ],
  "message": "success"
}
```

```text
POST open
  auth_phone: string
  uid: integer
  mobile_key: string
```

Приложение считает открытие успешным, когда поле `message` содержит
`success` без учёта регистра.

Для `get_facility` приложение отдельно распознаёт сообщения `Key Invalid` и
`Unauthorized`. Интеграция обрабатывает их как необходимость повторной
авторизации.

## Камера

Поле `camera` является полным динамическим URL. Клиент выполняет обычный
`GET`, декодирует тело ответа как изображение и периодически получает новый
снимок. HLS, RTSP, WebRTC и WebSocket в клиентском контракте этой версии не
используются.

На реальном сервере подтверждён ответ `image/jpeg`. Отдельный недоступный
источник может вернуть HTTP 503; такая ошибка относится только к снимку этой
камеры и не должна прерывать обновление списка КПУ.

Сетевой клиент приложения использует стандартный OkHttp без пользовательских
заголовков, нестандартных таймаутов и собственного certificate pinning.

## Неиспользуемые пока методы

```text
GET create_guest
  auth_phone, uid, mobile_key, guest_name, guest_phone

GET get_tickets
  auth_phone, mobile_key
```

Эти методы не включены в публичный интерфейс интеграции до проверки реальных
ответов сервера.
