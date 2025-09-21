# Security Guidelines 🔒

## 🔑 API Key Management

### ❌ Never commit these files:
- `.env` (contains actual API keys)
- `config/secrets.json`  
- Any file with actual credentials

### ✅ Safe to commit:
- `.env.example` (template with placeholder values)
- All source code files
- Configuration files without secrets

## 🛡️ Before GitHub Upload

### 1. Verify .env is clean:
```bash
cat backend/.env
# Should show: GEMINI_API_KEY=your_gemini_api_key_here
```

### 2. Check .gitignore covers:
- [x] `.env`
- [x] `venv/`
- [x] `node_modules/` 
- [x] `__pycache__/`
- [x] `*.log`

### 3. Verify no secrets in code:
```bash
# Search for potential API keys in code
grep -r "AIzaSy" . --exclude-dir=.git || echo "✅ No API keys found"
grep -r "sk-" . --exclude-dir=.git || echo "✅ No OpenAI keys found"  
```

## 🚀 Deployment Security

### Server Deployment:
- Store `.env` file securely on server (not in Git)
- Use environment variables for production
- Restrict file permissions: `chmod 600 .env`

### Cloud Deployment:
- Use Google Cloud Secret Manager
- Set environment variables in Cloud Run
- Never hardcode secrets in Docker images

## 🔍 Security Checklist

- [ ] API keys removed from all committed files
- [ ] `.env` file contains only template values
- [ ] `.gitignore` includes all sensitive patterns
- [ ] No hardcoded secrets in source code
- [ ] Server permissions properly configured
- [ ] Production uses environment variables

## 📞 Reporting Security Issues

If you find a security vulnerability, please email security@yourapp.com instead of creating a public issue.
