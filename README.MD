```
from apps.account.services import register_company
import datetime
register_company(email="user1@test.com",password="secret123",first_name="John",last_name="Doe",company_name="Test1",birthday=datetime.date(1990,1,1),gender
```

```
stripe listen --all-snapshot --forward-to http://127.0.0.1:8000/api/accounts/stripe-webhook
```
