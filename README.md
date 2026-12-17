# CodeGuide

**AI assistant for understanding and consuming FastAPI APIs.**

CodeGuide is an AI-powered assistant that analyzes FastAPI endpoints and their related implementation to explain how developers can use an API without manually navigating its source code.

Developers can ask questions about available endpoints and receive accurate, source-grounded explanations, request examples, response structures, and error descriptions in their preferred language.

## English

### Initial Features (Version 1)

- Discover FastAPI routes, HTTP methods, and endpoint parameters.
- Analyze request and response schemas.
- Trace authentication, authorization, and permission requirements.
- Discover related services, dependencies, models, and business logic.
- Identify request validation rules and possible HTTP errors.
- Explain the meaning and conditions of each error response.
- Generate realistic request and response examples.
- Provide cURL examples showing how to call each endpoint.
- Answer API-related questions using an LLM and relevant source-code context.
- Support questions and explanations in the developer's preferred language.
- Monitor local source files and update the API knowledge base when relevant code changes.

### Analysis Scope

CodeGuide focuses exclusively on FastAPI APIs and the code required to understand their behavior.

It analyzes endpoints and follows their dependencies into relevant services, schemas, models, and business logic.

It does not aim to provide general-purpose codebase documentation or explain unrelated application components.

### Source Configuration

**Version 1:** Analyze FastAPI projects from a local filesystem path.

**Future versions:** Support Git repositories, including GitHub and GitLab.

### Technology

- Python
- FastAPI
- Python AST
- SQLite (local database)
- sqlite-vec (vector search)
- OpenRouter (GLM-5.3 Free)

### Database Strategy

CodeGuide starts with SQLite and sqlite-vec.

- No external database server required.
- Simple local installation.
- Store API metadata, analysis results, and vector embeddings locally.
- Perform semantic search without a separate vector database.

**Future:** PostgreSQL + pgvector can replace SQLite when larger deployments or more demanding workloads require it.

### Development Principle

Build CodeGuide incrementally. Each milestone must be small, testable, and independently useful.

---

## فارسی

<div dir="rtl" align="right">

**دستیار هوشمند برای درک و استفاده از APIهای FastAPI**

برنامه CodeGuide یک دستیار هوشمند مبتنی بر هوش مصنوعی است که APIهای پروژه‌های FastAPI و کدهای مرتبط با آن‌ها را تحلیل می‌کند تا توسعه‌دهندگان بتوانند بدون نیاز به بررسی دستی کد منبع، نحوه استفاده از APIها را درک کنند.

توسعه‌دهندگان می‌توانند درباره APIهای موجود سؤال بپرسند و توضیحاتی دقیق و مبتنی بر کد واقعی، شامل نحوه فراخوانی، ورودی‌ها، خروجی‌ها و خطاهای احتمالی را به زبان دلخواه خود دریافت کنند.

### قابلیت‌های اولیه (نسخه اول)

- شناسایی Routeها، متدهای HTTP و پارامترهای APIهای FastAPI
- تحلیل Schemaهای ورودی و خروجی
- بررسی نیازمندی‌های احراز هویت و سطح دسترسی کاربران
- شناسایی سرویس‌ها، وابستگی‌ها، مدل‌ها و منطق تجاری مرتبط با هر API
- شناسایی قوانین اعتبارسنجی ورودی‌ها و خطاهای احتمالی HTTP
- توضیح مفهوم هر خطا و شرایطی که باعث رخ دادن آن می‌شود
- تولید نمونه‌های واقعی از درخواست‌ها و پاسخ‌های API
- ارائه مثال‌های cURL برای نحوه فراخوانی هر API
- پاسخ‌گویی به سؤالات مرتبط با API با استفاده از LLM و اطلاعات استخراج‌شده از کد منبع
- ارائه پاسخ‌ها و توضیحات به زبان دلخواه توسعه‌دهنده
- بررسی تغییرات فایل‌های محلی و به‌روزرسانی پایگاه دانش APIها در صورت تغییر کدهای مرتبط

### محدوده تحلیل

تمرکز CodeGuide فقط بر APIهای FastAPI و کدهایی است که برای درک رفتار آن‌ها لازم هستند.

برنامه CodeGuide هر Endpoint را تحلیل کرده و برای درک عملکرد آن، وابستگی‌های مرتبط، سرویس‌ها، Schemaها، مدل‌ها و منطق تجاری مورد استفاده را دنبال می‌کند.

هدف پروژه، مستندسازی عمومی تمام بخش‌های یک پروژه یا توضیح کدهای نامرتبط با API نیست.

### نحوه دریافت کد منبع

**نسخه اول:** تحلیل پروژه‌های FastAPI از طریق مسیر یک پوشه محلی.

**نسخه‌های آینده:** پشتیبانی از مخازن Git مانند GitHub و GitLab.

### تکنولوژی‌ها

- Python
- FastAPI
- Python AST
- SQLite (پایگاه داده محلی)
- sqlite-vec (جستجوی برداری)
- OpenRouter (مدل GLM-5.3 Free)

### استراتژی پایگاه داده

در نسخه اولیه از SQLite و sqlite-vec استفاده می‌کنیم.

- بدون نیاز به نصب و راه‌اندازی سرور دیتابیس
- نصب و استفاده آسان به‌صورت محلی
- ذخیره اطلاعات APIها، نتایج تحلیل و بردارهای متنی
- جستجوی معنایی بدون نیاز به دیتابیس برداری جداگانه

**در آینده:** در صورت افزایش حجم پروژه یا نیاز به استقرار در مقیاس بزرگ‌تر، امکان مهاجرت به PostgreSQL و pgvector وجود خواهد داشت.

### اصول توسعه

CodeGuide به‌صورت تدریجی توسعه داده می‌شود. هر مرحله باید کوچک، قابل تست و به‌تنهایی کاربردی باشد.

</div>