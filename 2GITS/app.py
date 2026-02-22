import streamlit as st
import pandas as pd
from datetime import datetime
import json
import time
from typing import Dict, Any
from db import db, Campaign, Lead, Contact, EmailSequence
from agents import run_hunter_agent, run_scout_agent, run_detective_agent, run_negotiator_agent
from services.emailer import EmailService
from services.notifications import notification_service
from services.crm import crm_service, AmoCRMProvider, BitrixProvider

# Инициализация состояния
if 'smtp_config' not in st.session_state:
    st.session_state.smtp_config = {
        'server': '',
        'port': 587,
        'login': '',
        'password': '',
        'sender_name': ''
    }

if 'campaign_metrics' not in st.session_state:
    st.session_state.campaign_metrics = {
        'leads_found': 0,
        'emails_generated': 0,
        'emails_sent_today': 0
    }

if 'telegram_config' not in st.session_state:
    st.session_state.telegram_config = {
        'bot_token': '',
        'chat_id': ''
    }

# ==========================================
# 1. НАСТРОЙКИ СТРАНИЦЫ И ДИЗАЙНА
# ==========================================
st.set_page_config(
    page_title="AI-Sales | Автоматизация B2B",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed" # Прячем сайдбар по умолчанию для красоты
)

# Кастомный CSS в стиле 2026
custom_css = """
<style>
    /* Системные элементы */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Основные стили */
    .stApp {
        background: linear-gradient(135deg, #ffffff 0%, #f5f7fa 100%);
        color: #1E1E1E;
    }
    
    /* Современная типографика */
    h1, h2, h3 {
        font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #1E1E1E;
    }

    /* Базовый текст */
    p, div, span {
        color: #2D3748;
    }

    /* Метки и подписи */
    label, .stMarkdown {
        color: #4A5568 !important;
    }
    
    /* Карточки и контейнеры */
    [data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlock"] {
        padding: 1.5rem;
        border-radius: 16px;
        background: white;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    /* Таблицы */
    .stDataFrame {
        background: white;
    }

    /* Метрики */
    [data-testid="stMetricValue"] {
        color: #2D3748;
    }
    
    [data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlock"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 25px rgba(0, 0, 0, 0.1);
    }
    
    /* Кнопки */
    .stButton > button {
        border-radius: 12px;
        padding: 0.6rem 1.5rem;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2D46B9 0%, #1E3A8A 100%);
        border: none;
    }
    
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #3B55C8 0%, #2D46B9 100%);
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(45, 70, 185, 0.25);
    }
    
    /* Инпуты и селекты */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stTextArea > div > div > textarea {
        border-radius: 12px;
        border: 2px solid #E5E7EB;
        padding: 0.75rem 1rem;
        transition: all 0.2s ease;
    }
    
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #2D46B9;
        box-shadow: 0 0 0 3px rgba(45, 70, 185, 0.1);
    }
    
    /* Стили для кнопок тарифов */
    .pricing-card {
        border: 1px solid var(--primary-color);
        border-radius: 10px;
        padding: 2rem;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: transform 0.3s;
    }
    .pricing-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.15);
    }
    .pricing-price {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin: 1rem 0;
    }
    .pricing-features {
        list-style: none;
        padding: 0;
        text-align: left;
        margin-bottom: 2rem;
    }
    .pricing-features li {
        margin-bottom: 0.5rem;
        color: #555;
    }
    /* Градиентный текст для заголовка */
    .gradient-text {
        background: linear-gradient(to right, #1f77b4, #ff7f0e);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 3rem;
    }
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# Инициализируем состояние (залогинен ли пользователь)
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False # Пока ставим False, чтобы показать лендинг

# ==========================================
# 2. ГЛАВНАЯ СТРАНИЦА (ЛЕНДИНГ И ТАРИФЫ)
# ==========================================
# Боковая навигация
nav_selection = st.sidebar.radio(
    "Навигация",
    ["📊 Дашборд", "⚙️ Настройки SMTP", "🔌 Интеграции", "💎 Тарифы"]
)

if nav_selection == "⚙️ Настройки SMTP":
    st.title("Настройки SMTP")
    with st.form("smtp_settings"):
        st.session_state.smtp_config['server'] = st.text_input(
            "SMTP Сервер",
            value=st.session_state.smtp_config['server']
        )
        st.session_state.smtp_config['port'] = st.number_input(
            "Порт",
            value=st.session_state.smtp_config['port']
        )
        st.session_state.smtp_config['login'] = st.text_input(
            "Логин",
            value=st.session_state.smtp_config['login']
        )
        st.session_state.smtp_config['password'] = st.text_input(
            "Пароль",
            value=st.session_state.smtp_config['password'],
            type="password"
        )
        st.session_state.smtp_config['sender_name'] = st.text_input(
            "Имя отправителя (опционально)",
            value=st.session_state.smtp_config['sender_name']
        )
        
        if st.form_submit_button("Сохранить настройки"):
            st.success("Настройки SMTP сохранены!")
            
        # Тестовый email
        test_email = st.text_input("Email для тестирования")
        if st.button("Отправить тестовое письмо"):
            if all([st.session_state.smtp_config['server'],
                   st.session_state.smtp_config['login'],
                   st.session_state.smtp_config['password']]):
                email_service = EmailService(st.session_state.smtp_config)
                success = email_service.send_email(
                    test_email,
                    "Тестовое письмо",
                    "Это тестовое письмо от AI Sales Assistant."
                )
                if success:
                    st.success("Тестовое письмо отправлено!")
                else:
                    st.error("Ошибка отправки.")
            else:
                st.error("Заполните все обязательные поля SMTP!")

elif nav_selection == "🔌 Интеграции":
    st.title("Интеграции")
    
    # Telegram уведомления
    with st.form("telegram_settings"):
        st.subheader("🔔 Уведомления в Telegram")
        st.session_state.telegram_config['bot_token'] = st.text_input(
            "Bot Token",
            value=st.session_state.telegram_config['bot_token'],
            type="password"
        )
        st.session_state.telegram_config['chat_id'] = st.text_input(
            "Chat ID",
            value=st.session_state.telegram_config['chat_id']
        )
        
        if st.form_submit_button("Сохранить настройки Telegram"):
            if st.session_state.telegram_config['bot_token'] and st.session_state.telegram_config['chat_id']:
                notification_service.telegram_token = st.session_state.telegram_config['bot_token']
                st.success("Настройки Telegram сохранены!")
                
                # Тестовое уведомление
                success = notification_service.send_telegram_notification(
                    [st.session_state.telegram_config['chat_id']],
                    "✅ Уведомления настроены успешно!"
                )
                if success:
                    st.toast("Тестовое уведомление отправлено!")
                else:
                    st.error("Ошибка отправки тестового уведомления")
            else:
                st.warning("Заполните все поля!")

elif nav_selection == "💎 Тарифы":
    st.markdown('<h1 class="gradient-text" style="text-align: center;">Замените отдел продаж одним ИИ-Агентом</h1>', unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center; color: #666;'>Автоматический поиск лидов, OSINT-разведка контактов и генерация гипер-персонализированных B2B писем.</h3>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.write("") # Отступ
        # Кнопка входа (которая пока просто переключает состояние)
        if st.button("🚀 ПОПРОБОВАТЬ БЕСПЛАТНО (Вход для Founder)", use_container_width=True, type="primary"):
            st.session_state.logged_in = True
            st.rerun() # Перезагружаем страницу

    st.divider()
    
    # --- Блок Преимуществ ---
    st.markdown("<h2 style='text-align: center;'>Как это работает?</h2>", unsafe_allow_html=True)
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
         st.info("### 1. Поиск Базы\nВы задаете нишу. Наш агент 'Хантер' сканирует интернет и собирает список самых горячих компаний.")
    with col_f2:
         st.warning("### 2. OSINT Разведка\nАгент 'Детектив' парсит сайты компаний и ищет email-адреса ЛПР в открытых источниках.")
    with col_f3:
         st.success("### 3. Персонализация\nАгент 'Переговорщик' (Qwen 32B) анализирует свежие новости компании и пишет уникальное холодное письмо.")

    st.divider()

    # --- Блок Тарифов (Заглушка) ---
    st.markdown("<h2 style='text-align: center;'>Тарифы</h2>", unsafe_allow_html=True)
    st.write("")
    
    col_t1, col_t2, col_t3 = st.columns(3)
    
    with col_t1:
        st.markdown("""
        <div class="pricing-card">
            <h3>Starter</h3>
            <div class="pricing-price">$99<span>/мес</span></div>
            <ul class="pricing-features">
                <li>✅ 500 лидов в месяц</li>
                <li>✅ Базовый парсинг контактов</li>
                <li>✅ Генерация писем (Llama 3)</li>
                <li>❌ Авто-отправка (SMTP)</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Купить Starter", key="btn1", use_container_width=True):
             st.toast("Интеграция с Stripe в разработке!")
             
    with col_t2:
        st.markdown("""
        <div class="pricing-card" style="border: 2px solid #1f77b4; transform: scale(1.05);">
            <div style="background-color: #1f77b4; color: white; padding: 5px; border-radius: 5px; margin-bottom: 10px; font-weight: bold;">ХИТ ПРОДАЖ</div>
            <h3>Pro</h3>
            <div class="pricing-price">$299<span>/мес</span></div>
            <ul class="pricing-features">
                <li>✅ 2 500 лидов в месяц</li>
                <li>✅ Глубокий OSINT-поиск контактов</li>
                <li>✅ <b>Премиум ИИ (Qwen 32B)</b></li>
                <li>✅ Выгрузка в CSV/Excel</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Купить Pro", key="btn2", use_container_width=True, type="primary"):
             st.toast("Интеграция с Stripe в разработке!")

    with col_t3:
        st.markdown("""
        <div class="pricing-card">
            <h3>Enterprise</h3>
            <div class="pricing-price">$999<span>/мес</span></div>
            <ul class="pricing-features">
                <li>✅ Безлимит лидов</li>
                <li>✅ Интеграция с вашей CRM (API)</li>
                <li>✅ Авто-рассылка с 'прогревом'</li>
                <li>✅ Персональный менеджер</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Связаться с нами", key="btn3", use_container_width=True):
             st.toast("Интеграция формы обратной связи в разработке!")

# ==========================================
# 3. ЛИЧНЫЙ КАБИНЕТ (ДАШБОРД ГЕНЕРАЦИИ)
# ==========================================
else:
    # Кнопка выхода в верхнем углу
    col_out1, col_out2 = st.columns([10, 1])
    with col_out2:
         if st.button("Выйти"):
             st.session_state.logged_in = False
             st.rerun()

    st.title("🎛️ Терминал Лидогенерации (Pro-аккаунт)")
    st.markdown("Добро пожаловать, Founder. Ваш баланс лидов: **Безлимит (Beta)**.")
    
    # Разделяем экран на настройки и рабочую зону
    col_setup, col_work = st.columns([1, 2])
    
    with col_setup:
        st.subheader("1. Настройки Кампании")
        with st.container(border=True):
            target_niche = st.text_input(
                "Кого ищем? (Ниша)", 
                value="Финансовые компании в Москве",
                help="Например: 'SaaS стартапы', 'Застройщики в Дубае'."
            )
            number_of_leads = st.slider("Количество лидов (для теста)", 1, 10, 3)
            
            st.divider()
            target_role = st.text_input("Должность ЛПР", value="Директор по маркетингу")
            our_product = st.text_area(
                "Ваш Оффер (Что продаем?)", 
                value="Услуги performance-маркетинга с оплатой за результат (CPA).",
                height=100
            )
            
            start_button = st.button("🚀 ЗАПУСТИТЬ ИИ-КОНВЕЙЕР", type="primary", use_container_width=True)

    with col_work:
        st.subheader("2. Рабочий Монитор")
        
        # Метрики
        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric("Лидов найдено", st.session_state.campaign_metrics['leads_found'])
        with m2:
            st.metric("Писем сгенерировано", st.session_state.campaign_metrics['emails_generated'])
        with m3:
            st.metric("Отправлено сегодня", st.session_state.campaign_metrics['emails_sent_today'])
        
        # Аналитика кампаний
        with st.expander("📊 Аналитика", expanded=True):
            tab1, tab2 = st.tabs(["Общая статистика", "Конверсии"])
            
            with tab1:
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Open Rate", "32%", "↑2%")
                with col2:
                    st.metric("Reply Rate", "12%", "↑5%")
                with col3:
                    st.metric("Meeting Rate", "3%", "↓1%")
                with col4:
                    st.metric("Deals", "1", "New")
                    
            with tab2:
                # Симуляция графика конверсий
                import plotly.graph_objects as go
                
                fig = go.Figure()
                fig.add_trace(go.Funnel(
                    y = ["Отправлено", "Открыто", "Ответили", "Встречи", "Сделки"],
                    x = [100, 32, 12, 3, 1],
                    textinfo = "value+percent initial"
                ))
                
                fig.update_layout(
                    title="Воронка конверсий",
                    showlegend=False,
                    height=400
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
        # --- ЛОГИКА ГЕНЕРАЦИИ (Запускается по кнопке) ---
        if start_button:
            if not target_niche or not our_product:
                st.error("Заполните нишу и оффер!")
            else:
                results_df = pd.DataFrame(columns=["Компания", "Домен", "Контакты", "Бизнес-Сводка", "Письмо"])
                
                with st.status("Инициализация ИИ-Агентов...", expanded=True) as status:
                    
                    st.write(f"🕵️‍♂️ **Хантер** ищет базу: *{target_niche}*...")
                    companies_list = run_hunter_agent(niche=target_niche, count=number_of_leads)
                    
                    if not companies_list:
                        status.update(label="Хантер не нашел компаний. Попробуйте другой запрос.", state="error")
                        st.stop()
                        
                    st.write(f"📦 База собрана ({len(companies_list)} шт): {', '.join(companies_list)}")
                    progress_bar = st.progress(0)
                    
                    for index, target_company in enumerate(companies_list):
                        st.markdown(f"### ⚙️ {target_company}")
                        
                        col_a, col_b = st.columns(2)
                        
                        # Скаут
                        with col_a:
                            with st.spinner("Разведка домена и новостей..."):
                                scout_dossier = run_scout_agent(target_company)
                                target_domain = scout_dossier.get("domain", "Домен не найден")
                                company_news = scout_dossier.get("news", "Нет данных.")
                                st.success(f"🌐 Домен: {target_domain}")
                        
                        # Детектив
                        with col_b:
                            with st.spinner("OSINT-поиск контактов..."):
                                if target_domain and target_domain != "Домен не найден":
                                    contact_info = run_detective_agent(domain=target_domain, company_name=target_company)
                                else:
                                    contact_info = "Пропущено"
                                st.info(f"📧 Контакты: {contact_info[:30]}...")

                        # Переговорщик
                        with st.spinner("Генерация персонализированного письма (Qwen 32B)..."):
                            email_text = run_negotiator_agent(
                                company_name=target_company,
                                company_info=company_news,
                                target_role=target_role,
                                our_product=our_product
                            )
                            
                        # Отправляем уведомление в Telegram
                        if st.session_state.telegram_config['bot_token']:
                            notification_service.notify_new_lead(
                                company=target_company,
                                domain=target_domain,
                                contacts=contact_info if isinstance(contact_info, dict) else {}
                            )
                        
                        # Сохраняем в БД
                        campaign_id = db.create_campaign(Campaign(
                            id=None,
                            name=f"Кампания {target_niche}",
                            niche=target_niche,
                            target_role=target_role,
                            offer=our_product,
                            created_at=datetime.now(),
                            status="active"
                        ))
                    
                        lead_id = db.create_lead(Lead(
                            id=None,
                            campaign_id=campaign_id,
                            company_name=target_company,
                            domain=target_domain,
                            company_info=company_news,
                            created_at=datetime.now()
                        ))
                    
                        if isinstance(contact_info, dict):
                            db.save_contacts(Contact(
                                id=None,
                                lead_id=lead_id,
                                emails=contact_info.get('emails', []),
                                phones=contact_info.get('phones', []),
                                social_links=contact_info.get('social_links', [])
                            ))
                    
                        email_data = json.loads(email_text)
                        db.save_sequence(EmailSequence(
                            id=None,
                            lead_id=lead_id,
                            initial_email=email_data['initial_email'],
                            follow_up_1=email_data['follow_up_1'],
                            follow_up_2=email_data['follow_up_2'],
                            next_send_at=datetime.now(),
                            sequence_step=0,
                            opt_out=False
                        ))
                    
                        # Обновляем метрики
                        st.session_state.campaign_metrics['leads_found'] += 1
                        st.session_state.campaign_metrics['emails_generated'] += 1
                    
                        # Добавляем в таблицу для отображения
                        new_row = pd.DataFrame([{
                            "Компания": target_company,
                            "Домен": target_domain,
                            "Контакты": str(contact_info),
                            "Бизнес-Сводка": company_news,
                            "Письмо": email_data['initial_email']
                        }])
                        results_df = pd.concat([results_df, new_row], ignore_index=True)
                        
                        with st.expander(f"✉️ Письма для {target_company}"):
                            try:
                                emails = json.loads(email_text)
                                tab1, tab2, tab3 = st.tabs(["Письмо 1", "Фоллоу-ап 1", "Фоллоу-ап 2"])
                                with tab1:
                                    st.text(emails['initial_email'])
                                with tab2:
                                    st.text(emails['follow_up_1'])
                                with tab3:
                                    st.text(emails['follow_up_2'])
                            except Exception as e:
                                st.error(f"Ошибка парсинга писем: {e}")
                                st.text(email_text)
                        
                        st.divider()
                        progress_bar.progress((index + 1) / len(companies_list))
                        
                    status.update(label=f"✅ Конвейер успешно обработал {len(companies_list)} лидов!", state="complete")

                # --- ВЫВОД РЕЗУЛЬТАТОВ ---
                st.subheader("📊 Ваша База Лидов (Готова к выгрузке)")
                st.dataframe(results_df, use_container_width=True)
                
                csv = results_df.to_csv(index=False, sep=';').encode('utf-8')
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.download_button(
                        label="⬇️ СКАЧАТЬ БАЗУ (CSV)",
                        data=csv,
                        file_name='ai_leads_database.csv',
                        mime='text/csv',
                        type="primary",
                        use_container_width=True
                    )
                
                # Экспорт в CRM
                st.divider()
                st.subheader("📤 Экспорт в CRM")
                col_crm1, col_crm2 = st.columns([3, 1])
                with col_crm1:
                    selected_crm = st.selectbox(
                        "Выберите CRM систему",
                        ["amoCRM", "Bitrix24"]
                    )
                with col_crm2:
                    if st.button("Экспортировать", type="primary"):
                        with st.spinner("Экспортируем лиды..."):
                            time.sleep(1)  # Имитация экспорта
                            st.toast("✅ Лиды успешно отправлены в CRM!")
