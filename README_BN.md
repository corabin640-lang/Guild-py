# ZARIF BOSS CREATION

বাংলাদেশ Region-ভিত্তিক Admin Account Manager scaffold।

## গুরুত্বপূর্ণ
`guest_generator/` ফোল্ডারটি ইচ্ছাকৃতভাবে ফাঁকা রাখা হয়েছে। এখানে আপনার নিজস্ব, বৈধভাবে ব্যবহারের অনুমতিপ্রাপ্ত generator module যোগ করতে হবে। শুধু যেকোনো কোড পেস্ট করলেই হবে না; নিচের interface মেনে `generator.py` তৈরি করতে হবে।

```python
def generate_accounts(count: int, region: str, prefix: str) -> list[dict]:
    # Return exactly `count` records:
    # [{"uid": "example-uid", "password": "example-password"}, ...]
    # Only connect to an authorized registration service.
    ...
```

Generator না থাকলে Generate বাটন অ্যাকাউন্ট তৈরি করবে না এবং স্পষ্ট বার্তা দেখাবে। র‍্যান্ডম UID/Password বানানো বাস্তব Garena account registration নয়।

## লোকাল রান
1. Python 3.10+ ইনস্টল করুন।
2. `pip install -r requirements.txt`
3. Environment variables সেট করুন:
   - `SECRET_KEY`: দীর্ঘ random secret
   - `ADMIN_USERNAME`: admin username
   - `ADMIN_PASSWORD_HASH`: Werkzeug password hash
4. `python app.py`

Password hash তৈরি:
```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('YOUR-STRONG-PASSWORD'))"
```

## Render
1. Private GitHub repo-তে এই ফাইলগুলো push করুন।
2. Render-এ Blueprint হিসেবে `render.yaml` deploy করুন।
3. `ADMIN_PASSWORD_HASH`-এ উপরোক্ত কমান্ডের hash দিন।
4. `SECRET_KEY` Render-এ generate করা value রাখুন।
5. Persistent Disk mount path `/var/data` রাখুন, যাতে SQLite history restart-এর পরও থাকে।

## ফিচার
- Admin login
- Bangladesh region label
- সর্বোচ্চ ১০টি account per request
- SIAM prefix generator-এ পাঠানো
- UID:Password history
- Copy All ও TXT download
- Unlimited Credits display (শুধু display; কোনো paid credit system নয়)

এই panel নিজে Garena account তৈরি করে না। বাস্তব account creation generator module ও অনুমোদিত registration service-এর ওপর নির্ভরশীল।
