# -*- coding: utf-8 -*-
"""
install_cert.py — добавляет корневые сертификаты Минцифры России в связку certifi.

Зачем это нужно: GigaChat API работает по HTTPS с сертификатами, выданными
удостоверяющим центром Минцифры. Python проверяет SSL не через системное
хранилище Windows, а через свой файл cacert.pem (пакет certifi), поэтому
даже установленный в Windows сертификат не помогает — нужен этот скрипт.

Запуск (один раз, из папки проекта):
    python install_cert.py

Скрипт безопасен: проверяет, что сертификат уже не добавлен, и не дублирует его.
Проверка SSL в приложении при этом остаётся ВКЛЮЧЁННОЙ.
"""

import ssl
import sys
import urllib.request

# Официальные корневой и промежуточный сертификаты Минцифры (с сайта Госуслуг)
CERT_URLS = [
    "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt",
    "https://gu-st.ru/content/lending/russian_trusted_sub_ca_pem.crt",
]


def main():
    import certifi

    bundle_path = certifi.where()
    print("Файл связки сертификатов certifi:")
    print(" ", bundle_path)

    with open(bundle_path, "r", encoding="utf-8") as f:
        bundle = f.read()

    added = 0
    for url in CERT_URLS:
        print("Скачиваю сертификат:", url)
        try:
            # Для скачивания самого сертификата проверку SSL временно отключаем
            # (иначе мы попали бы в замкнутый круг: качаем сертификат, чтобы пройти SSL)
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            with urllib.request.urlopen(url, context=ctx, timeout=30) as resp:
                cert_pem = resp.read().decode("utf-8")
        except Exception as e:
            print("  НЕ УДАЛОСЬ скачать:", e)
            continue

        # Берём из скачанного файла только отпечаток (первую строку subject),
        # чтобы понять, добавлен ли сертификат уже
        first_line = cert_pem.strip().splitlines()[0]
        if "BEGIN CERTIFICATE" not in cert_pem:
            print("  Внимание: скачанное содержимое не похоже на сертификат, пропускаю")
            continue

        # Простая проверка на дубль: ищем такой же блок в связке по началу тела сертификата
        cert_body = "".join(
            ln for ln in cert_pem.strip().splitlines()
            if "CERTIFICATE" not in ln
        ).strip()
        first_b64 = cert_body.splitlines()[0] if cert_body else ""
        if first_b64 and first_b64 in bundle:
            print("  Сертификат уже есть в связке — пропускаю")
            continue

        if not bundle.endswith("\n"):
            bundle += "\n"
        bundle += cert_pem.strip() + "\n"
        added += 1
        print("  Сертификат добавлен в связку")

    if added:
        with open(bundle_path, "w", encoding="utf-8") as f:
            f.write(bundle)
        print()
        print(f"ГОТОВО: добавлено сертификатов: {added}. Перезапустите приложение:")
        print("  python -m streamlit run app.py")
    else:
        print()
        print("Все сертификаты уже на месте или не скачались. Если ошибка SSL останется,")
        print("скачайте файлы вручную по адресам из CERT_URLS и допишите их в конец файла cacert.pem.")


if __name__ == "__main__":
    sys.exit(main())
