import time
import csv
import re
import random # <--- Для имитации человека (случайные паузы)
from agents import run_hunter_agent, run_scout_agent, run_detective_agent, run_negotiator_agent, run_mailer_agent

def main():
    print("🚀 АВТОНОМНЫЙ ЗАВОД ЛИДОВ (БЕЗОПАСНАЯ РАССЫЛКА) ЗАПУЩЕН...\n")
    
    results_csv = "autonomous_leads.csv"
    
    # =========================================================
    # ВАШИ НАСТРОЙКИ (Меняйте под себя)
    # =========================================================
    target_niche = "B2B SaaS стартапы в России, которые недавно привлекали инвестиции"
    number_of_leads = 5  
    
    target_role = "Founder или CEO"
    our_product = "Платформа AI-агентов, которая полностью автоматизирует процесс лидогенерации и холодных продаж, заменяя целый отдел SDR."
    
    # ⚠️ НАСТРОЙКИ БЕЗОПАСНОСТИ РАССЫЛКИ ⚠️
    SEND_REAL_EMAILS = False        # Поставьте True, когда будете готовы реально отправлять
    MAX_EMAILS_PER_DAY = 30         # Жесткий лимит для защиты личного Gmail от бана
    
    emails_sent_today = 0           # Счетчик отправленных писем
    # =========================================================
    
    print(f"🎯 ВАШ ПРИКАЗ: Найти {number_of_leads} компаний в нише '{target_niche}'.")
    if SEND_REAL_EMAILS:
         print(f"⚠️ ВНИМАНИЕ: БОЕВОЙ РЕЖИМ. ПИСЬМА БУДУТ ОТПРАВЛЯТЬСЯ РЕАЛЬНЫМ ЛЮДЯМ (Лимит: {MAX_EMAILS_PER_DAY}/день).")
    else:
         print(f"🛡️ ТЕСТОВЫЙ РЕЖИМ. Письма будут только генерироваться и сохраняться в CSV.")
    print("-" * 60)

    # --- ЭТАП 0: ХАНТЕР ---
    print("\n🕵️‍♂️ ЭТАП 0: Выпускаем Хантера на поиски базы...")
    companies_list = run_hunter_agent(niche=target_niche, count=number_of_leads)
    
    if not companies_list:
        print("❌ Хантер вернулся с пустыми руками. Завершаю работу.")
        return
        
    print(f"\n📦 Хантер собрал базу: {companies_list}")
    print("-" * 60)

    with open(results_csv, mode="w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter=';')
        writer.writerow(["Компания", "Домен", "Контакты (Парсинг + OSINT)", "Бизнес-Сводка", "Сгенерированное Письмо", "Статус Отправки"])

    # --- ЗАПУСКАЕМ КОНВЕЙЕР ---
    for index, target_company in enumerate(companies_list):
        print(f"\n=======================================================")
        print(f"[{index + 1}/{len(companies_list)}] Обработка лида: {target_company}")
        print(f"=======================================================\n")
        
        # Проверка дневного лимита ПЕРЕД началом работы с компанией
        if SEND_REAL_EMAILS and emails_sent_today >= MAX_EMAILS_PER_DAY:
             print(f"🛑 СТОП-КРАН: Достигнут дневной лимит отправки ({MAX_EMAILS_PER_DAY} писем).")
             print("   Конвейер останавливается для защиты вашего почтового ящика от бана.")
             break # Полностью выходим из цикла
        
        # --- ЭТАП 1: Скаут ---
        print("   🔍 Скаут ищет новости и официальный сайт...")
        scout_dossier = run_scout_agent(target_company)
        target_domain = scout_dossier.get("domain")
        company_news = scout_dossier.get("news", "Нет данных.")
        if not target_domain: target_domain = "Домен не найден"

        # --- ЭТАП 2: Детектив ---
        contact_info = "Поиск пропущен"
        if target_domain != "Домен не найден":
            contact_info = run_detective_agent(domain=target_domain, company_name=target_company)
        else:
            print("   ⚠️ Домен не найден, Детектив пропускает шаг.")

        # --- ЭТАП 3: Переговорщик ---
        print("   ✍️ Переговорщик пишет письмо (и проверяет сам себя)...")
        email_text = run_negotiator_agent(
            company_name=target_company,
            company_info=company_news,
            target_role=target_role,
            our_product=our_product
        )
        
        # --- ЭТАП 4: ПОЧТАЛЬОН (Безопасная отправка) ---
        send_status = "Не отправлялось (Тестовый режим)"
        
        if "@" in contact_info and SEND_REAL_EMAILS:
            # Берем первый попавшийся email из найденных (Детектив может найти несколько, они через запятую)
            first_email = contact_info.split(',')[0].strip()
            
            # Вытаскиваем тему из первой строки сгенерированного письма
            email_lines = email_text.split('\n')
            subject = "Предложение о сотрудничестве"
            body = email_text
            
            if email_lines and ("Тема:" in email_lines[0] or "Subject:" in email_lines[0]):
                 # Убираем слово "Тема:" и берем сам текст
                 subject = email_lines[0].replace("Тема:", "").replace("Subject:", "").replace("**", "").strip()
                 # Оставляем тело письма со второй строки
                 body = "\n".join(email_lines[1:]).strip()

            print(f"   📧 Почтальон готовит отправку на: {first_email}")
            print(f"      Тема: {subject}")
            
            # ФИЗИЧЕСКАЯ ОТПРАВКА
            send_status = run_mailer_agent(to_email=first_email, subject=subject, body_text=body)
            
            if "успешно" in send_status.lower():
                 emails_sent_today += 1
                 print(f"   📈 Отправлено сегодня: {emails_sent_today}/{MAX_EMAILS_PER_DAY}")
            
            print(f"   Статус: {send_status}")
            
        elif "@" in contact_info and not SEND_REAL_EMAILS:
             send_status = "Готово к отправке (Почтальон отключен)"
             print("   ⚠️ Email найден, письмо готово. Отправка отключена (SEND_REAL_EMAILS = False).")
        else:
             send_status = "Нет email-адреса"
             print("   ⚠️ Нет email-адреса. Почтальон пропускает шаг.")

        # --- ЭТАП 5: Сохраняем в CSV ---
        with open(results_csv, mode="a", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, delimiter=';')
            writer.writerow([
                target_company,
                target_domain,
                contact_info,
                str(company_news).replace('\n', ' '),
                email_text,
                send_status # Добавили колонку со статусом
            ])
            
        print(f"   ✅ Данные по {target_company} сохранены.")
        
        # --- ИМИТАЦИЯ ЧЕЛОВЕКА (Случайная пауза) ---
        if index < len(companies_list) - 1:
             # Если боевой режим - пауза большая (от 2 до 5 минут)
             if SEND_REAL_EMAILS:
                  wait_time = random.randint(120, 300) 
                  print(f"   ☕ Имитация человека: Пью кофе {wait_time} секунд перед следующим письмом...")
             # Если тестовый режим - пауза маленькая (от 5 до 15 секунд, просто чтобы не заспамить Tavily)
             else:
                  wait_time = random.randint(5, 15)
                  print(f"   ⏳ Техническая пауза {wait_time} секунд...")
                  
             time.sleep(wait_time)

    print(f"\n🏁 АВТОНОМНЫЙ ЦИКЛ ЗАВЕРШЕН!")
    print(f"📊 База лидов обновлена: {results_csv}")

if __name__ == "__main__":
    main()
