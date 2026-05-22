## Page 1

Документация API TRUCKMOTORS  Оглавление:  Ссылка на скачивание коллекции методов в POSTMAN   1  1. Метод PreProboy — поиск брендов по номеру   2  2. Метод Proboy — поиск деталей по номеру и бренду   3  3. Метод BuyDetail — оформление заказа, 1 заказ = 1 позиция   6  4. Метод Orders — получение списка заказов   8  5. Метод TryDeleteOrder — удаление заказа   12  6. Метод GetOnlineTree - получение списка контрагентов, складов, маршрутов и  интервалов доставки   14  7. Метод ChangeRoute — изменение способа получения/адреса получения в  массиве заказов   17  8. Тестовые данные   19  Ссылка на скачивание коллекции методов в POSTMAN

---

## Page 2

1. Метод PreProboy — поиск брендов по номеру  URL:   https://api.tmtr.ru/API.asmx/PreProboy  Метод:   POST  Параметры запроса:  Параметр   Тип   Описание  article   string   Артикул для поиска  Пример запроса:  curl --location   --request POST   'https://api.tmtr.ru/API.asmx/PreProboy' \  --header 'login: Л огин_пользователя ' \  --header 'password:   Пароль_пользователя ' \  --header 'Content-Type: application/json' \  --data '{"article": "8745"}'  Параметры ответа:  Поле   Тип   Описание  article   string   Код детали  brand   string   Бренд производителя  raiting   int   Рейтинг бренда  name   string   Название товара  Пример ответа:  [  {  "article": "8745",  "brand": "Se-M Lastik",  "raiting": 0,  "name": null  },  {  "article": "8745",  "brand": "NGK",  "raiting": 0,  "name": "Комплект в/в проводов RC-OP1213"  }]

---

## Page 3

2. Метод Proboy — поиск деталей по номеру и бренду  URL:   https://api.tmtr.ru/API.asmx/Proboy  Метод:   POST  Параметры запроса  Параметр   Тип   Описание  article   string   Артикул  brand   string   Бренд  Пример запроса  curl --location --request POST 'https://api.tmtr.ru/API.asmx/Proboy' \  --header 'login:   Логин_пользователя ' \  --header 'password:   Пароль_пользователя ' \  --header 'Content-Type: application/json' \  --data '{"article": "0101057", "brand": "VADEN"}'  Параметры ответа:  Поле   Тип   Описание  DeadLine   string   Срок актуальности предложения или последняя дата доступности  товара (часто пусто).  OS   int   Тип поставки:  OS = 1 - Склад ТракМоторс  OS = 2 - В пути  OS = 3 - Склад Партнерской сети (ПС)  ShowedQuantity   string   Количество товара, отображаемое пользователю (доступный  остаток).  DeliveryDate   string (ISO  8601)  Ожидаемая дата поставки.  MinPartyQuantity   int   Минимальная партия заказа (минимум единиц товара, которые  можно купить).  MinPackQuantity   int   Минимальное количество в одной упаковке (например, продаётся по  10 штук).  GuarantedDate   string   Гарантированная дата поставки (если есть).  PriceLastUpdateDate   string / null   Дата последнего обновления цены.

---

## Page 4

Ver   float   Версия записи (служебное поле, используется для внутреннего  контроля).  VerVsrok   float   Дополнительная версия по срокам (служебное поле).  CrossID   int   Уникальный идентификатор товара (используется для операций  покупки).  HashCode   int   Уникальный хэш результата поиска (связан с конкретным запросом).  Article   string   Артикул детали.  Producer   string   Производитель(бренд) детали.  Nomenclature   string   Описание/наименование товара.  Price   float   Цена за единицу товара.  StockIdentifier   string   Внутренний код склада, где находится товар.  StockName   string   Название склада.  PriceId   int   Идентификатор прайс-листа (служебное поле).  PriceDetailId   int   Идентификатор записи в прайс-листе (служебное поле).  StorageCode   string   Код хранения / ячейки склада.  DeliveryPeriod   int   Срок поставки в днях (0 — в наличии на складе).  OrderIdentify   string / null   Служебное поле  Пример ответа:  [  {  "DeadLine": "",  "OS": 1,  "ShowedQuantity": "1",  "DeliveryDate": "0001-01-01T00:00:00",  "MinPartyQuantity": 0,  "MinPackQuantity": 0,  "GuarantedDate": null,  "PriceLastUpdateDate": null,  "Ver": 0,  "VerVsrok": 0,  "CrossID": 14802786,  "HashCode": -400162797,  "Article": "0101057",  "Producer": "Vaden",  "Nomenclature": "Патрубок компрессора",  "Price": 1627.40,  "StockIdentifier": "00000000009",  "StockName": "Краснодар",  "PriceId": 0,

---

## Page 5

"PriceDetailId": 0,  "StorageCode": "00000001449",  "DeliveryPeriod": 0,  "OrderIdentify": null  }]

---

## Page 6

3. Метод BuyDetail — оформление заказа, 1 заказ = 1 позиция  URL:   https://api.tmtr.ru/API.asmx/BuyDetail  Метод:   POST  Параметры запроса  Параметр   Тип   Описание  CrossID   int   ID товара из метода   Proboy  HashCode   int   Уникальный идентификатор из метода   Proboy  WantedQuantity   int   Количество для покупки  Comment   string   комментарий, необязательное поле  Пример тела запроса  curl --location --request POST 'https://api.tmtr.ru/API.asmx/BuyDetail' \  --header 'login:   Логин_пользователя ' \  --header 'password:   Пароль_пользователя ' \  --header 'Content-Type: application/json' \  --data '{"CrossID": 14802786, "HashCode": 2035589729, "WantedQuantity": 1, “Comment”:”Текст комментария”}  Параметры ответа  Поле   Тип   Описание  status   string   Статус операции ( ok   -   заказ   создан   успешно   /   error   -   заказ   не  создан,   есть   ошибка )  msg   string   Сообщение об ошибке (если есть)  error   string   Описание ошибки (если есть)  Пример успешного ответа  {  "status": "ok",  "msg": null  }  Пример неуспешного ответа  Ошибка   Обозначение

---

## Page 7

{"status":   "error",   "msg":   "Sequence  contains   no   matching   element"}  HashCode не соответствует данным из поиска  "msg":   "Object   reference   not   set   to   an  instance   of   an   object."  Не найден товар с указанным   CrossID

---

## Page 8

4. Метод Orders — получение списка заказов  URL:   https://api.tmtr.ru/API.asmx/Orders  Метод:   POST  Пример запроса:  curl --location --request POST 'https://api.tmtr.ru/API.asmx/Orders' \  --header 'login:   Логин_пользователя ' \  --header 'password:   Пароль_пользователя ' \  --header 'Content-Type: application/json' \  --data '’  Параметры ответа:  Поле   Тип   Описание  OS   int   Тип поставки:  OS = 1 - Склад ТракМоторс  OS = 2 - В пути  OS = 3 - Склад Партнерской сети (ПС)  RouteDate   string   Дата маршрута доставки (если применимо).  Route_IDPart   int   Идентификатор маршрута.  Route_GuidPart   string   GUID маршрута.  Route_AddrPart   string   Адрес маршрута / пункт доставки.  TrashRouteID   int   Внутренний идентификатор маршрута (если  задан).  KagentID   string   Уникальный идентификатор контрагента  (покупателя).  RouteIDFull   string   Составной идентификатор маршрута  (объединяет ID, GUID, адрес).  Getter   string   Идентификатор получателя груза (контрагента).  DeliveryPeriodFrom   string   Начало периода доставки (если указано).  DeliveryPeriodTo   string   Конец периода доставки.  GuarantedDate   string   Гарантированная дата исполнения заказа.  Hash   string /  null  Хэш для служебных операций.

---

## Page 9

Params1C   string   Дополнительные параметры из 1С (если есть).  HashValue   int   Хэш-значение для идентификации операции.  StoreCode   string   Код склада, на котором хранится товар.  DayDate   string   Отображаемая дата маршрута (формат  "ДД.ММ").  OtkazDate   string   Дата отказа от заказа (если был отменён).  OtkazDateString   string   Короткий формат даты отказа (например  "01.01").  DeliveryType   string   Тип доставки (например, “Филиал”, “ТК”,  “Самовывоз”).  CanBeDeleted   bool   Возможность удаления заказа пользователем.  IsReadyToShip   bool   Признак готовности к отгрузке.  Quantity   int   Количество позиций в заказе.  Sum   float   Общая сумма заказа.  CrossID   int   Идентификатор товара (используется при  покупках).  TrashID   int   Идентификатор заказа (в системе TMTR).  WarehouseRef   string   Склад отгрузки.  Date   string   Дата создания заказа.  Producer   string   Производитель товара/Бренд товара.  Article   string   Артикул товара.  Nomenclature   string   Наименование товара.  Price   float   Цена за единицу товара.  State   string   Текущий статус заказа (“На складе”, “Ожидает  подтверждения поставщиком”).  Warehouse   string   Название склада.  Manager   string   Ответственный менеджер.

---

## Page 10

Comment   string   Комментарий по заказу.  TransportCompany   string   Название транспортной компании (если доставка  через ТК).  ТМ_TRASH_ID   string   Дублирующее поле идентификатора заказа.  KagentName   string   Имя контрагента (покупателя).  UnusualPrice   bool   Признак нестандартной цены.  BgColor   string   Цвет строки (для интерфейсов).  ErrCode   int   Код ошибки, если возникла при обработке.  ErrMsg   string /  null  Сообщение об ошибке.  DatePlan   string   Плановая дата отгрузки.  DateFact   string   Фактическая дата отгрузки.  NumberOrder   string /  null  Номер заказа во внешней системе.  PosRet   bool   Признак возвратной позиции.  Balls   int   Баллы / бонусы за заказ.  PriceID   int   ID прайс-листа.  PromoID   int   ID акции (если заказ участвовал в промо).  Srorage   string   Код ячейки или зоны хранения (опечатка в  названии — поле “Storage”).  YandexPrice, yandexguid, yandexstatus,  sberpayed  misc   Служебные поля для интеграции с внешними  системами.  Пример ответа:  [  {  "OS": 1,  "RouteDate": "2999-12-31T23:59:00",  "Route_IDPart": 100000,  "Route_GuidPart": "3c0ba671-05f6-4e8a-9ce4-da943a0f41f2",  "Route_AddrPart": "Без доставки",  "TrashRouteID": 0,  "KagentID": "d76451ab-067e-11e8-a23c-00155d04c904",  "RouteIDFull": "100000;3c0ba671-05f6-4e8a-9ce4-da943a0f41f2;Без доставки",  "Getter": "d76451ab-067e-11e8-a23c-00155d04c904",  "DeliveryPeriodFrom": "0001-01-01T00:00:00",

---

## Page 11

"DeliveryPeriodTo": "0001-01-01T00:00:00",  "DeliveryComment": "Без доставки",  "GuarantedDate": "1900-01-01T00:00:00",  "Hash": null,  "Sborka": false,  "Params1C": "",  "HashValue": 0,  "StoreCode": "00000000009",  "DayDate": "31.12",  "ksplacement": null,  "ksdelivery": null,  "OtkazDate": "0001-01-01T00:00:00",  "OtkazDateString": "01.01",  "DeadLine": 0,  "YandexPrice": 0,  "DeliveryType": "Филиал",  "KSDeliveryDate": "0001-01-01T00:00:00",  "KSPlacementDate": "0001-01-01T00:00:00",  "sberpayed": 0,  "yandexguid": null,  "yandexstatus": 0,  "CanBeDeleted": false,  "IsReadyToShip": true,  "BgColor": "",  "Quantity": 1,  "Sum": 105.72,  "UnusualPrice": false,  "CrossID": 5509338,  "TrashID": 50107244,  "WarehouseRef": "Краснодар",  "ErrCode": 0,  "ErrMsg": null,  "Date": "2025-10-07T12:32:16",  "OrderIdentify": "",  "RowNumber": null,  "Producer": "Sampa",  "Article": "020.451",  "Nomenclature": "Гайка универсальная HM22*1.5-10/H27/SW32",  "Type": false,  "Number": 1,  "Price": 105.72,  "State": "На складе",  "Warehouse": "Краснодар",  "DatePlan": "1900-01-01T00:00:00",  "DateFact": "0001-01-01T00:00:00",  "Manager": "Тестовый",  "Comment": "",  "TransportCompany": "",  "ТМ_TRASH_ID": "50107244",  "NumberOrder": null,  "Srorage": "",  "PosRet": false,  "Balls": 0,  "PriceID": 0,  "PromoID": 0,  "KagentName": "18й автобусный парк (ТЕСТОВЫЙ) 33"  }]

---

## Page 12

5. Метод TryDeleteOrder — удаление заказа  URL:   https://api.tmtr.ru/API.asmx/TryDeleteOrder  Метод:   POST  Параметры запроса  Параметр   Тип   Описание  TrashID   int   ID удаляемого заказа  ( TrashID   из метода Orders)  Пример запроса  curl --location   --request POST   'https://api.tmtr.ru/API.asmx/TryDeleteOrder' \  --header 'login:   Логин_пользователя ' \  --header 'password:   Пароль_пользователя ' \  --header 'Content-Type: application/json' \  --data '{"TrashID":   50209380 }'  Успешное выполнение операции  {"status": "ok"}

---

## Page 13

6. Метод GetOnlineTree - получение списка контрагентов, складов, маршрутов и интервалов доставки  Данные из этого метода используются для изменения способа получения заказа (склады, контрагент, маршруты, даты отправки)  URL:  https://api.tmtr.ru/API.asmx/GetOnlineTree  Метод:   POST  Пример запроса  curl --location --request POST 'https://api.tmtr.ru/API.asmx/GetOnlineTree' \  --header 'login:   Логин_пользователя ' \  --header 'password:   Пароль_пользователя ' \  --header 'Content-Type: application/json' \  --data '{}'  Структура ответа:  Уровень 1 — Склады  Поле   Тип   Описание  StoreCode   string   Код склада (уникальный идентификатор склада в системе TMTR).  StoreName   string   Название склада.   Используется для метода изменения способа  получения.  KagentWithRoutesInst   array   Список контрагентов, относящихся к данному складу.  Уровень 2 — Контрагенты  Поле   Тип   Описание  InPdz   bool   Флаг: находится ли контрагент в просрочке (ПДЗ).  KagentPriority   int   Приоритет контрагента в списке.  StoreCode   string   Код склада, к которому привязан контрагент.  StoreName   string   Название склада.  KagentName   string   Полное наименование контрагента.

---

## Page 14

KagentShortName   string   Короткое имя (для интерфейса).  KagentID   string   Уникальный идентификатор контрагента (GUID).  Используется для метода изменения способа получения.  DefGruz   int   Признак основного грузополучателя (0 — нет, 1 — да).  KagentForGruz   string   Идентификатор грузополучателя (если отличается от контрагента).  RouteWithDatesInst   array   Список маршрутов и доступных дат доставки.  Уровень 3 — Маршруты  Поле   Тип   Описание  RoutePriority   int   Приоритет маршрута (для сортировки).  RouteID   string   Уникальный идентификатор маршрута (формат:   код;GUID;адрес ).  Используется для метода изменения способа получения.  Необходимо разбить строку по разделителю “;”  RouteName   string   Название маршрута (обычно формат: “Город — адрес доставки”).  MasDates   array(string)   Список ближайших дат отгрузки.  Используется для метода изменения способа получения  MasDates1   array(string)   Расширенный список возможных дат отгрузки (обычно на месяц  вперёд).  MasDates2   array(object)   Расширенный список с интервалами доставки.  MasDates3   array   Зарезервировано, обычно пустое.  Уровень 4 — Элементы массива MasDates2  Поле   Тип   Описание  DateOtgruzka   string (ISO 8601)   Дата отгрузки со склада.  DateDostavka   string (ISO 8601)   Дата прибытия заказа к клиенту.  IntervalS   string (ISO 8601 time)   Начало интервала доставки (например,   11:00 ).

---

## Page 15

IntervalPo   string (ISO 8601 time)   Конец интервала доставки (например,   13:00 ).  ISTK   bool   Признак доставки транспортной компанией (true —  ТК, false — собственный транспорт).  Пример ответа в формате JSON  [  {  "StoreCode": "00000000001",  "StoreName": "Москва",  "KagentWithRoutesInst": [  {  "InPdz": false,  "KagentPriority": 1,  "StoreCode": "00000000001",  "StoreName": "Москва",  "KagentName": "ООО «Тестовый клиент Москва»",  "KagentShortName": "Тест Москва",  "KagentID": "a7b3c4d5-067e-11e8-a23c-00155d04c904",  "DefGruz": 1,  "KagentForGruz": "a7b3c4d5-067e-11e8-a23c-00155d04c904",  "RouteWithDatesInst": [  {  "RoutePriority": 1,  "RouteID": "18;9aa7b331-550d-11e2-814e-00155d013501;Москва, Волгоградский пр-т 45",  "RouteName": "Москва, Волгоградский пр-т 45",  "MasDates": [  "2025-10-09T09:00:00",  "2025-10-10T09:00:00",  "2025-10-11T09:00:00"  ],  "MasDates1": [  "2025-10-12T09:00:00",  "2025-10-13T09:00:00"  ],  "MasDates2": [  {  "DateOtgruzka": "2025-10-09T08:00:00",  "DateDostavka": "2025-10-09T12:00:00",  "IntervalS": "10:00",  "IntervalPo": "12:00",  "ISTK": false  },  {  "DateOtgruzka": "2025-10-10T08:00:00",  "DateDostavka": "2025-10-10T15:00:00",

---

## Page 16

"IntervalS": "13:00",  "IntervalPo": "15:00",  "ISTK": false  },  {  "DateOtgruzka": "2025-10-11T08:00:00",  "DateDostavka": "2025-10-11T17:00:00",  "IntervalS": "15:00",  "IntervalPo": "17:00",  "ISTK": true  }  ],  "MasDates3": []  }  ]  }  ]  }  ]

---

## Page 17

7. Метод ChangeRoute — изменение способа получения/адреса получения в массиве заказов  URL:   https://api.tmtr.ru/API.asmx/ChangeRoute  Метод:   POST  Параметры запроса  Параметр   Тип   Описание  TrashIDs   array   Массив заказов для изменения маршрута (из  метода Orders)  StoreName   string   Название склада (из метода Orders)  KagentID   string   Идентификатор контрагента (из метода  GetOnlineTree)  Route_IDPart   int   ID маршрута (из метода GetOnlineTree)  Route_GuidPart   string   GUID маршрута (из метода GetOnlineTree)  RouteDate   string   Дата маршрута (из метода GetOnlineTree)  Reciever   string   Грузополучатель (из метода GetOnlineTree)  Скриншот с примером откуда тянуть параметры из метода GetOnlineTree

---

## Page 18

Пример тела запроса  curl --location   --request POST   'https://api.tmtr.ru/API.asmx/ChangeRoute' \  --header 'login:   Логин_пользователя ' \  --header 'password:   Пароль_пользователя ' \  --header 'Content-Type: application/json' \  --data '{"TrashIDs": [{"TrashID": 50177215}], "StoreName":"Москва", "KagentID": "d76451ab-067e-11e8-a23c-00155d04c904", "Route_IDPart": 21, "Route_GuidPart": "20195ca9-7f36-11e3-bd1a-00155dfecc00", "RouteDate":"2025-11-10T13:15:00", "Reciever":"d76451ab-067e-11e8-a23c-00155d04c904" }'  Успешный ответ  {"status":   "ok"}

---

## Page 19

8. Тестовые данные  Поле   Значение  login   <TMTR_LOGIN> password   <TMTR_PASSWORD>

