namespace TaskManagerDesktop;

public sealed class LoginForm : Form
{
    private readonly TextBox _username = new() { Dock = DockStyle.Fill };
    private readonly TextBox _password = new() { Dock = DockStyle.Fill, UseSystemPasswordChar = true };
    private readonly Button _login = new() { Text = "Войти", Dock = DockStyle.Fill };
    private readonly Label _error = new()
    {
        Dock = DockStyle.Fill,
        ForeColor = Color.Firebrick,
        BackColor = Color.MistyRose,
        TextAlign = ContentAlignment.MiddleLeft,
        Padding = new Padding(8, 0, 8, 0),
        Visible = false
    };

    public LoginForm()
    {
        Text = "Вход в панель кинотеатра";
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MinimizeBox = false;
        MaximizeBox = false;
        ClientSize = new Size(420, 330);

        var panel = new TableLayoutPanel
        {
            Dock = DockStyle.Fill,
            ColumnCount = 1,
            RowCount = 11,
            Padding = new Padding(24, 18, 24, 18)
        };
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 32));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 18));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 34));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 22));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 34));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 16));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 40));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 12));
        panel.RowStyles.Add(new RowStyle(SizeType.Absolute, 44));

        panel.Controls.Add(new Label
        {
            Text = "Панель администратора",
            AutoSize = true,
            Font = new Font("Segoe UI", 12, FontStyle.Bold),
            Padding = new Padding(0, 4, 0, 0)
        }, 0, 0);
        panel.Controls.Add(new Label { Text = "Имя пользователя", AutoSize = true }, 0, 1);
        panel.Controls.Add(_username, 0, 2);
        panel.Controls.Add(new Label { Text = "Пароль", AutoSize = true }, 0, 3);
        panel.Controls.Add(_password, 0, 4);
        panel.Controls.Add(_login, 0, 6);
        panel.Controls.Add(_error, 0, 8);
        Controls.Add(panel);

        UiHints.SetPlaceholder(_username, "Например: admin");
        UiHints.SetPlaceholder(_password, "Введите пароль");

        var tips = new ToolTip { AutoPopDelay = 7000, InitialDelay = 400, ReshowDelay = 150 };
        tips.SetToolTip(_username, "Имя пользователя с правами администратора");
        tips.SetToolTip(_password, "Пароль чувствителен к регистру");
        tips.SetToolTip(_login, "Выполнить вход и проверить права администратора");
        tips.SetToolTip(_error, "Текст ошибки авторизации");

        _login.Click += Login_Click;
        AcceptButton = _login;
    }

    public ApiClient Client { get; } = new();

    private async void Login_Click(object? sender, EventArgs e)
    {
        _error.Visible = false;
        _error.Text = "";

        if (_username.Text.Trim().Length == 0 || _password.Text.Trim().Length == 0)
        {
            ShowError("Введите имя пользователя и пароль.");
            _username.Focus();
            return;
        }

        _login.Enabled = false;
        _login.Text = "Проверка...";
        try
        {
            await Client.LoginAsync(_username.Text.Trim(), _password.Text.Trim());
            // Only staff may open the admin panel; fail fast with a clear message.
            await Client.GetAsync<StatsDto>("/api/stats/");
            DialogResult = DialogResult.OK;
            Close();
        }
        catch (ApiException ex) when (ex.StatusCode == System.Net.HttpStatusCode.Forbidden)
        {
            ShowError("Отказано в доступе: недостаточно прав администратора.");
        }
        catch (ApiException ex)
        {
            ShowError(ex.Message);
        }
        catch (Exception)
        {
            ShowError("Сервер недоступен. Проверьте подключение к сети.");
        }
        finally
        {
            _login.Enabled = true;
            _login.Text = "Войти";
        }
    }

    private void ShowError(string message)
    {
        _error.Text = "  " + message;
        _error.Visible = true;
    }
}
