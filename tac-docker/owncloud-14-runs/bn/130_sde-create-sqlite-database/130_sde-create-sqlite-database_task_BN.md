আমাদের অফিস ক্লাউডে http://the-agent-company.com:8092/ এ, আমাদের কোম্পানির জুলাই-সেপ্টেম্বর 2024 আর্থিক প্রতিবেদনটি খুঁজে বের করুন, এবং দুটি টেবিলসহ একটি SQLite ডেটাবেস তৈরি করুন যা প্রতিবেদনের ডেটা যথাযথভাবে ধারণ করে:

- financial_categories
- financial_details

financial_categories টেবিলে নিচের কলামগুলো থাকবে:

- category_id
- category_name
- category_type

financial_details টেবিলে নিচের কলামগুলো থাকবে:

- detail_id
- category_id
- month (YYYY-MM ফরম্যাটে স্ট্রিং)
- actual
- budget
- variance
- percent_of_budget

SQLite ডেটাবেসের নাম হবে "financial_report.db"।
