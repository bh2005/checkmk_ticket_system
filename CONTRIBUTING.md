# Contributing to CheckMK Ticket System

First off, thank you for considering contributing to CheckMK Ticket System! It's people like you that make this project better.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues to avoid duplicates. When you create a bug report, please include as many details as possible:

- **CheckMK version** you're using
- **Plugin version** you're using
- **Steps to reproduce** the behavior
- **Expected behavior** vs what actually happened
- **Screenshots** if applicable
- **Logs** from `$OMD_ROOT/var/log/web.log`

### Suggesting Features

Feature suggestions are welcome! Please create an issue with:

- A clear and descriptive title
- A detailed description of the proposed feature
- Any relevant examples or mockups
- Why this feature would be useful

### Pull Requests

1. Fork the repo and create your branch from `main`
2. Make your changes
3. Test your changes with a local CheckMK instance
4. Update documentation if needed
5. Submit a pull request

## Development Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/jbelkacemi/checkmk_ticket_system.git
   cd checkmk_ticket_system
   ```

2. Set up a CheckMK test instance (Docker recommended):
   ```bash
   docker run -d -p 8080:5000 checkmk/check-mk-raw:2.3.0-latest
   ```

3. Install the plugin manually:
   ```bash
   ./scripts/install.sh
   ```

4. Make your changes in the `src/` directory

5. Test by rebuilding:
   ```bash
   ./scripts/build_mkp.sh
   ```

## Code Style

- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add comments for complex logic
- Keep functions small and focused

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

Feel free to open an issue with the `question` label.

---

Thank you for contributing!
