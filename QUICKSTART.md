# Quick Start Guide - Mercenary Growth Operator

Get up and running with the Growth Operator in under 5 minutes.

## Prerequisites

- Python 3.11+ installed
- Git (if cloning from repository)
- Terminal/command line access

## 🚀 Quick Setup

### 1. Environment Setup

```bash
# Clone or navigate to the project directory
cd mercenary-growth-operator

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
make install-dev
# OR: pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration (add your API keys)
nano .env  # or your preferred editor
```

### 3. Verify Setup

```bash
# Test logging system
python verify_logging.py

# Check application
python -m src.cli --version
```

### 4. Start the Application

Choose your preferred method:

#### Option A: Python Script
```bash
python start.py --debug
```

#### Option B: Shell Script
```bash
./start.sh --debug
```

#### Option C: Direct CLI
```bash
python -m src.cli run --debug
```

#### Option D: Make Command
```bash
make run-dev
```

## 🛠️ Development Workflow

### Common Commands

```bash
# Run tests
make test

# Code formatting
make format

# Code linting
make lint

# Generate documentation
make docs

# Clean temporary files
make clean
```

### Using the CLI

```bash
# Show help
python -m src.cli --help

# Check status
python -m src.cli status

# List campaigns
python -m src.cli campaign list

# Create a campaign
python -m src.cli campaign create \
  --name "Test Campaign" \
  --type audience_growth \
  --budget 1000

# View analytics dashboard
python -m src.cli analytics dashboard

# Generate reports
python -m src.cli analytics report --format json
```

## 📊 Monitoring

### Log Files
- Application logs: `logs/growth_operator.log`
- Debug logs: `logs/growth_operator_debug.log`

### Health Check
```bash
# Check application status
make monitor

# View recent logs
make logs

# View errors only
make logs-error
```

## 🔧 Configuration Tips

### Development Settings
- Set `GROWTH_DEBUG=true` for verbose logging
- Use `GROWTH_TEST_MODE=true` to prevent real API calls
- Set `GROWTH_GENERATE_MOCK_DATA=true` for sample data

### API Configuration
The system supports multiple APIs:
- **TikTok**: App ID, App Secret, Access Token
- **YouTube**: API Key, Client ID, Client Secret
- **Email**: SendGrid, Mailchimp API keys
- **OpenAI**: API Key for content generation

### Database Options
- **Development**: SQLite (default)
- **Production**: PostgreSQL (recommended)
- **Testing**: In-memory SQLite

## 🚨 Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Make sure you're in the project root
   pwd
   # Should show: /path/to/mercenary-growth-operator
   ```

2. **Permission Errors**
   ```bash
   # Make scripts executable
   chmod +x start.py start.sh verify_logging.py
   ```

3. **Missing Dependencies**
   ```bash
   # Reinstall dependencies
   make install-dev
   ```

4. **Log Directory Issues**
   ```bash
   # Create directories manually
   mkdir -p logs data exports reports temp
   ```

### Environment Variables

Key environment variables for troubleshooting:

```bash
export GROWTH_DEBUG=true          # Enable debug mode
export GROWTH_LOG_LEVEL=DEBUG     # Verbose logging
export GROWTH_TEST_MODE=true      # Use mock APIs
export PYTHONPATH="${PWD}/src"    # Set Python path
```

## 📚 Next Steps

1. **Configure API Keys**: Add real API credentials to `.env`
2. **Create First Campaign**: Use the CLI to create a test campaign
3. **Review Documentation**: Check the main README.md
4. **Explore Code**: Start with `src/main.py` and `src/cli.py`
5. **Run Tests**: Execute `make test` to run the test suite

## 💡 Tips

- Use `make help` to see all available commands
- Check `kaizen_journal.md` for recent improvements
- Run `python -m src.cli init` to generate config templates
- Use Docker with `make docker-dev` for containerized development

## 🎯 Ready to Launch?

Once configured, the Growth Operator will:
- Monitor multiple marketing channels
- Optimize campaigns automatically  
- Generate performance reports
- Manage A/B tests
- Track KPIs and revenue metrics

Happy growth hacking! 🚀