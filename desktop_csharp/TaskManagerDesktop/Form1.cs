using ClosedXML.Excel;

namespace TaskManagerDesktop;

public sealed class Form1 : Form
{
    private readonly ApiClient _api;
    private readonly TabControl _tabs = new() { Dock = DockStyle.Fill };
    private readonly Label _status = new() { AutoSize = true, Text = "Готово" };

    private readonly DataGridView _movies = Grid();
    private readonly DataGridView _cinemas = Grid();
    private readonly DataGridView _halls = Grid();
    private readonly DataGridView _sessions = Grid();
    private readonly DataGridView _bookings = Grid();
    private readonly DataGridView _tickets = Grid();
    private readonly DataGridView _users = Grid();
    private readonly DataGridView _cinemaStats = Grid();
    private readonly ComboBox _movieStatus = new()
    {
        DropDownStyle = ComboBoxStyle.DropDownList,
        Width = 120,
        Margin = new Padding(3)
    };
    private readonly Label _stats = new()
    {
        AutoSize = false,
        Dock = DockStyle.Fill,
        TextAlign = ContentAlignment.MiddleLeft,
        Text = "—"
    };
    private readonly ToolTip _tips = new() { AutoPopDelay = 7000, InitialDelay = 400, ReshowDelay = 150 };

    private static readonly string[] MovieStatuses = { "soon", "now", "archive" };
    private static readonly string[] SessionStatuses = { "scheduled", "cancelled", "completed" };
    private static readonly string[] BookingStatuses = { "pending", "confirmed", "cancelled" };
    private static readonly string[] BoolValues = { "true", "false" };

    public Form1(ApiClient api)
    {
        _api = api;
        Text = "Панель администратора кинотеатра";
        StartPosition = FormStartPosition.CenterScreen;
        WindowState = FormWindowState.Maximized;
        BuildUi();
        this.Load += async (_, _) => await RefreshAllAsync();
    }

    private static DataGridView Grid()
    {
        var grid = new DataGridView
        {
            Dock = DockStyle.Fill,
            AutoGenerateColumns = true,
            AllowUserToAddRows = false,
            ReadOnly = true,
            SelectionMode = DataGridViewSelectionMode.FullRowSelect,
            MultiSelect = false,
            AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill
        };
        // Справочники статусов отдаются кодами, а в таблице показываются подписи.
        grid.DataBindingComplete += (_, _) =>
        {
            if (grid.Columns["StatusLabel"] is { } statusColumn)
            {
                statusColumn.HeaderText = "Статус";
            }
        };
        return grid;
    }
    private void BuildUi()
    {
        var top = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 46, Padding = new Padding(8, 6, 8, 6) };
        top.Controls.Add(Button("Обновить", async (_, _) => await RefreshAllAsync()));
        top.Controls.Add(Button("Экспорт Excel", (_, _) => ExportExcel()));
        top.Controls.Add(_status);
        _status.ForeColor = Color.DimGray;

        var moviesPage = Page("Фильмы", _movies,
            Button("Добавить", async (_, _) => await AddMovieAsync()),
            Button("Изменить", async (_, _) => await EditMovieAsync()),
            Button("Удалить", async (_, _) => await DeleteAsync("/api/movies/", _movies, LoadMoviesAsync)));
        _movieStatus.Items.AddRange(MovieStatuses);
        _movieStatus.SelectedIndex = 0;
        var moviesToolbar = moviesPage.Controls.OfType<FlowLayoutPanel>().First();
        moviesToolbar.Controls.Add(_movieStatus);
        moviesToolbar.Controls.Add(Button("Сохранить статус", async (_, _) => await SaveMovieStatusAsync()));
        _tabs.TabPages.Add(moviesPage);
        _tabs.TabPages.Add(Page("Кинотеатры", _cinemas,
            Button("Добавить", async (_, _) => await AddCinemaAsync()),
            Button("Изменить", async (_, _) => await EditCinemaAsync()),
            Button("Удалить", async (_, _) => await DeleteAsync("/api/cinemas/", _cinemas, LoadCinemasAsync))));
        _tabs.TabPages.Add(Page("Залы", _halls,
            Button("Добавить", async (_, _) => await AddHallAsync()),
            Button("Изменить", async (_, _) => await EditHallAsync()),
            Button("Удалить", async (_, _) => await DeleteAsync("/api/halls/", _halls, LoadHallsAsync))));
        _tabs.TabPages.Add(Page("Сеансы", _sessions,
            Button("Добавить", async (_, _) => await AddSessionAsync()),
            Button("Изменить", async (_, _) => await EditSessionAsync()),
            Button("Удалить", async (_, _) => await DeleteAsync("/api/sessions/", _sessions, LoadSessionsAsync))));
        _tabs.TabPages.Add(Page("Бронирования", _bookings,
            Button("Изменить", async (_, _) => await EditBookingAsync()),
            Button("Удалить", async (_, _) => await DeleteAsync("/api/bookings/", _bookings, LoadBookingsAsync))));
        _tabs.TabPages.Add(Page("Билеты", _tickets,
            Button("Добавить", async (_, _) => await AddTicketAsync()),
            Button("Изменить", async (_, _) => await EditTicketAsync()),
            Button("Удалить", async (_, _) => await DeleteAsync("/api/tickets/", _tickets, LoadTicketsAsync))));
        _tabs.TabPages.Add(Page("Пользователи", _users));

        var analytics = new TabPage("Аналитика");
        var analyticsHeader = new Panel { Dock = DockStyle.Top, Height = 92, Padding = new Padding(14, 8, 14, 4) };
        var analyticsTitle = new Label
        {
            Text = "Сводная статистика по кинотеатрам",
            Dock = DockStyle.Top,
            Height = 30,
            Font = new Font("Segoe UI", 13, FontStyle.Bold)
        };
        _stats.Font = new Font("Segoe UI", 11);
        analyticsHeader.Controls.Add(_stats);
        analyticsHeader.Controls.Add(analyticsTitle);
        _cinemaStats.BackgroundColor = Color.White;
        _cinemaStats.RowHeadersVisible = false;
        _cinemaStats.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(248, 250, 252);
        _cinemaStats.ColumnHeadersDefaultCellStyle.Font = new Font("Segoe UI", 10, FontStyle.Bold);
        _cinemaStats.ColumnHeadersHeight = 40;
        _cinemaStats.RowTemplate.Height = 36;
        _cinemaStats.DefaultCellStyle.Font = new Font("Segoe UI", 11);
        _cinemaStats.AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill;
        _cinemaStats.AutoGenerateColumns = false;
        _cinemaStats.Columns.Add(new DataGridViewTextBoxColumn
        {
            HeaderText = "Кинотеатр", DataPropertyName = "Cinema", MinimumWidth = 260
        });
        _cinemaStats.Columns.Add(new DataGridViewTextBoxColumn
        {
            HeaderText = "Сеансов", DataPropertyName = "SessionsCount", MinimumWidth = 100
        });
        _cinemaStats.Columns.Add(new DataGridViewTextBoxColumn
        {
            HeaderText = "Билетов", DataPropertyName = "TicketsCount", MinimumWidth = 100
        });
        _cinemaStats.Columns.Add(new DataGridViewTextBoxColumn
        {
            HeaderText = "Выручка, ₽", DataPropertyName = "Revenue", MinimumWidth = 130,
            DefaultCellStyle = new DataGridViewCellStyle
            {
                Format = "N2", Alignment = DataGridViewContentAlignment.MiddleRight
            }
        });
        _cinemaStats.Columns.Add(new DataGridViewTextBoxColumn
        {
            HeaderText = "Средний чек, ₽", DataPropertyName = "AvgTicket", MinimumWidth = 140,
            DefaultCellStyle = new DataGridViewCellStyle
            {
                Format = "N2", Alignment = DataGridViewContentAlignment.MiddleRight
            }
        });
        analytics.Controls.Add(_cinemaStats);
        analytics.Controls.Add(analyticsHeader);
        _tabs.TabPages.Add(analytics);

        Controls.Add(_tabs);
        Controls.Add(top);
    }

    private Button Button(string text, EventHandler handler)
    {
        var button = new Button { Text = text, Width = 110, Margin = new Padding(3) };
        button.Click += handler;
        _tips.SetToolTip(button, text switch
        {
            "Обновить" => "Загрузить актуальные данные со всех разделов",
            "Экспорт Excel" => "Сохранить текущую таблицу в файл Excel",
            "Добавить" => "Создать новую запись",
            "Изменить" => "Изменить выбранную запись",
            "Удалить" => "Удалить выбранную запись",
            "Сохранить статус" => "Применить выбранный статус к фильму",
            _ => text
        });
        return button;
    }

    private TabPage Page(string title, DataGridView grid, params Button[] actions)
    {
        var page = new TabPage(title) { Padding = new Padding(0) };
        grid.BackgroundColor = Color.White;
        grid.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(248, 250, 252);
        page.Controls.Add(grid);
        var toolbar = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 42, Padding = new Padding(6, 4, 6, 4) };
        toolbar.Controls.Add(new Label { Text = "Поиск:", AutoSize = true, Padding = new Padding(0, 8, 4, 0) });
        var search = new TextBox { Width = 180, Margin = new Padding(3) };
        UiHints.SetPlaceholder(search, "Поиск по таблице");
        _tips.SetToolTip(search, "Начните вводить текст — строки таблицы отфильтруются");
        search.TextChanged += (_, _) => FilterGrid(grid, search.Text);
        toolbar.Controls.Add(search);
        foreach (var action in actions) toolbar.Controls.Add(action);
        page.Controls.Add(toolbar);
        return page;
    }

    private static void FilterGrid(DataGridView grid, string query)
    {
        var needle = query.Trim();
        foreach (DataGridViewRow row in grid.Rows)
        {
            if (row.IsNewRow) continue;
            if (needle.Length == 0)
            {
                row.Visible = true;
                continue;
            }
            var match = false;
            foreach (DataGridViewCell cell in row.Cells)
            {
                if (cell.Value?.ToString()?.Contains(needle, StringComparison.OrdinalIgnoreCase) == true)
                {
                    match = true;
                    break;
                }
            }
            row.Visible = match;
        }
    }

    private static T? Selected<T>(DataGridView grid) where T : class =>
        grid.CurrentRow?.DataBoundItem as T;

    private async Task RefreshAllAsync()
    {
        try
        {
            await Task.WhenAll(
                LoadMoviesAsync(), LoadCinemasAsync(), LoadHallsAsync(), LoadSessionsAsync(),
                LoadBookingsAsync(), LoadTicketsAsync(), LoadUsersAsync(), LoadStatsAsync());
            _status.Text = "Данные обновлены";
            _status.ForeColor = Color.DarkGreen;
        }
        catch (Exception ex)
        {
            _status.Text = "Ошибка загрузки";
            _status.ForeColor = Color.Firebrick;
            ShowError(ex);
        }
    }

    private Task LoadMoviesAsync() => LoadInto(_movies, () => _api.GetAsync<List<MovieDto>>("/api/movies/"));
    private Task LoadCinemasAsync() => LoadInto(_cinemas, () => _api.GetAsync<List<CinemaDto>>("/api/cinemas/"));
    private Task LoadHallsAsync() => LoadInto(_halls, () => _api.GetAsync<List<HallDto>>("/api/halls/"));
    private Task LoadSessionsAsync() => LoadInto(_sessions, () => _api.GetAsync<List<SessionDto>>("/api/sessions/"));
    private Task LoadBookingsAsync() => LoadInto(_bookings, () => _api.GetAsync<List<BookingDto>>("/api/bookings/"));
    private Task LoadTicketsAsync() => LoadInto(_tickets, () => _api.GetAsync<List<TicketDto>>("/api/tickets/"));
    private Task LoadUsersAsync() => LoadInto(_users, () => _api.GetAsync<List<UserDto>>("/api/users/"));

    private async Task LoadStatsAsync()
    {
        var stats = await _api.GetAsync<StatsDto>("/api/stats/");
        _stats.Text = $"Фильмы: {stats.Movies}   Сеансы: {stats.Sessions}   Залы: {stats.Halls}   " +
                      $"Бронирования: {stats.Bookings}   Билеты: {stats.Tickets}   Пользователи: {stats.Users}";
        var cinemas = await _api.GetAsync<List<CinemaStatsDto>>("/api/stats/cinemas/");
        _cinemaStats.DataSource =
            new System.Collections.ObjectModel.ObservableCollection<CinemaStatsDto>(cinemas);
    }

    private static async Task LoadInto<T>(DataGridView grid, Func<Task<List<T>>> loader)
    {
        grid.DataSource = new System.Collections.ObjectModel.ObservableCollection<T>(await loader());
        var search = grid.Parent?.Controls.OfType<FlowLayoutPanel>()
            .SelectMany(panel => panel.Controls.OfType<TextBox>())
            .FirstOrDefault();
        FilterGrid(grid, search?.Text ?? "");
    }

    private void ShowError(Exception ex)
    {
        var message = ex is ApiException api && api.StatusCode == null
            ? "Сервер временно недоступен. Повторите попытку позже"
            : ex.Message;
        MessageBox.Show(message, "Ошибка", MessageBoxButtons.OK, MessageBoxIcon.Error);
    }

    private async Task AddMovieAsync()
    {
        using var dialog = new EditDialog("Новый фильм", new[]
        {
            new FieldSpec("title", "Название"),
            new FieldSpec("description", "Описание"),
            new FieldSpec("status", "Статус", "soon", Options: MovieStatuses),
            new FieldSpec("duration", "Длительность", "90"),
            new FieldSpec("premiere_date", "Премьера", Kind: FieldKind.Date),
            new FieldSpec("genre", "Жанр ID")
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PostAsync<MovieDto>("/api/movies/", new
            {
                title = dialog.Values["title"], description = Blank(dialog.Values["description"]),
                status = dialog.Values["status"], duration = dialog.Int("duration"),
                premiere_date = Blank(dialog.Values["premiere_date"]), genre = NullableInt(dialog.Values["genre"])
            });
            await LoadMoviesAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task EditMovieAsync()
    {
        var movie = Selected<MovieDto>(_movies);
        if (movie == null) return;
        using var dialog = new EditDialog("Редактирование фильма", new[]
        {
            new FieldSpec("title", "Название", movie.Title),
            new FieldSpec("description", "Описание", movie.Description ?? ""),
            new FieldSpec("status", "Статус", movie.Status, Options: MovieStatuses),
            new FieldSpec("duration", "Длительность", movie.Duration.ToString()),
            new FieldSpec("premiere_date", "Премьера", movie.PremiereDate ?? "", Kind: FieldKind.Date),
            new FieldSpec("genre", "Жанр ID", movie.Genre?.ToString() ?? ""),
            new FieldSpec("author", "Автор ID", movie.Author.ToString(), ReadOnly: true)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PutAsync<MovieDto>($"/api/movies/{movie.Id}/", new
            {
                title = dialog.Values["title"], description = Blank(dialog.Values["description"]),
                status = dialog.Values["status"], duration = dialog.Int("duration"),
                premiere_date = Blank(dialog.Values["premiere_date"]), genre = NullableInt(dialog.Values["genre"]),
                author = dialog.Int("author")
            });
            await LoadMoviesAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    /// <summary>IT-03: change the selected movie status from the grid toolbar via PATCH.</summary>
    private async Task SaveMovieStatusAsync()
    {
        var movie = Selected<MovieDto>(_movies);
        if (movie == null)
        {
            MessageBox.Show("Выберите фильм в таблице", "Статус", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }
        try
        {
            var status = _movieStatus.SelectedItem?.ToString() ?? "soon";
            await _api.PatchAsync<MovieDto>($"/api/movies/{movie.Id}/", new { status });
            await LoadMoviesAsync();
            _status.Text = $"Статус фильма «{movie.Title}»: {status}";
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task AddCinemaAsync()
    {
        using var dialog = new EditDialog("Новый кинотеатр", new[]
        {
            new FieldSpec("name", "Название"), new FieldSpec("address", "Адрес"),
            new FieldSpec("phone", "Телефон"), new FieldSpec("is_active", "Работает", "true", Options: BoolValues)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PostAsync<CinemaDto>("/api/cinemas/", new
            {
                name = dialog.Values["name"], address = dialog.Values["address"],
                phone = Blank(dialog.Values["phone"]), is_active = Bool(dialog, "is_active")
            });
            await LoadCinemasAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task EditCinemaAsync()
    {
        var cinema = Selected<CinemaDto>(_cinemas);
        if (cinema == null) return;
        using var dialog = new EditDialog("Редактирование кинотеатра", new[]
        {
            new FieldSpec("name", "Название", cinema.Name),
            new FieldSpec("address", "Адрес", cinema.Address),
            new FieldSpec("phone", "Телефон", cinema.Phone ?? ""),
            new FieldSpec("is_active", "Работает", cinema.IsActive ? "true" : "false", Options: BoolValues)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PutAsync<CinemaDto>($"/api/cinemas/{cinema.Id}/", new
            {
                name = dialog.Values["name"], address = dialog.Values["address"],
                phone = Blank(dialog.Values["phone"]), is_active = Bool(dialog, "is_active")
            });
            await LoadCinemasAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task AddHallAsync()
    {
        using var dialog = new EditDialog("Новый зал", new[]
        {
            new FieldSpec("cinema", "Кинотеатр ID"), new FieldSpec("name", "Название"),
            new FieldSpec("rows_count", "Ряды", "5"), new FieldSpec("seats_per_row", "Мест в ряду", "10"),
            new FieldSpec("is_active", "Доступен", "true", Options: BoolValues)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PostAsync<HallDto>("/api/halls/", new
            {
                cinema = dialog.Int("cinema"), name = dialog.Values["name"],
                rows_count = dialog.Int("rows_count"), seats_per_row = dialog.Int("seats_per_row"),
                is_active = Bool(dialog, "is_active")
            });
            await LoadHallsAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task EditHallAsync()
    {
        var hall = Selected<HallDto>(_halls);
        if (hall == null) return;
        using var dialog = new EditDialog("Редактирование зала", new[]
        {
            new FieldSpec("cinema", "Кинотеатр ID", hall.Cinema.ToString()),
            new FieldSpec("name", "Название", hall.Name),
            new FieldSpec("rows_count", "Ряды", hall.RowsCount.ToString()),
            new FieldSpec("seats_per_row", "Мест в ряду", hall.SeatsPerRow.ToString()),
            new FieldSpec("is_active", "Доступен", hall.IsActive ? "true" : "false", Options: BoolValues)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PutAsync<HallDto>($"/api/halls/{hall.Id}/", new
            {
                cinema = dialog.Int("cinema"), name = dialog.Values["name"],
                rows_count = dialog.Int("rows_count"), seats_per_row = dialog.Int("seats_per_row"),
                is_active = Bool(dialog, "is_active")
            });
            await LoadHallsAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task AddSessionAsync()
    {
        using var dialog = new EditDialog("Новый сеанс", new[]
        {
            new FieldSpec("movie", "Фильм ID"), new FieldSpec("hall", "Зал ID"),
            new FieldSpec("starts_at", "Начало", DateTime.Now.AddDays(1).ToString("yyyy-MM-ddTHH:mm"), Kind: FieldKind.Date),
            new FieldSpec("price", "Цена", "300"), new FieldSpec("status", "Статус", "scheduled", Options: SessionStatuses)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PostAsync<SessionDto>("/api/sessions/", new
            {
                movie = dialog.Int("movie"), hall = dialog.Int("hall"), starts_at = dialog.Values["starts_at"],
                price = dialog.Money("price"), status = dialog.Values["status"]
            });
            await LoadSessionsAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task EditSessionAsync()
    {
        var session = Selected<SessionDto>(_sessions);
        if (session == null) return;
        using var dialog = new EditDialog("Редактирование сеанса", new[]
        {
            new FieldSpec("movie", "Фильм ID", session.Movie.ToString()),
            new FieldSpec("hall", "Зал ID", session.Hall.ToString()),
            new FieldSpec("starts_at", "Начало", session.StartsAt, Kind: FieldKind.Date),
            new FieldSpec("price", "Цена", session.Price.ToString(System.Globalization.CultureInfo.InvariantCulture)),
            new FieldSpec("status", "Статус", session.Status, Options: SessionStatuses)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PutAsync<SessionDto>($"/api/sessions/{session.Id}/", new
            {
                movie = dialog.Int("movie"), hall = dialog.Int("hall"), starts_at = dialog.Values["starts_at"],
                price = dialog.Money("price"), status = dialog.Values["status"]
            });
            await LoadSessionsAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task EditBookingAsync()
    {
        var booking = Selected<BookingDto>(_bookings);
        if (booking == null) return;
        using var dialog = new EditDialog("Бронирование", new[]
        {
            new FieldSpec("session", "Сеанс ID", booking.Session.ToString(), ReadOnly: true),
            new FieldSpec("status", "Статус", booking.Status, Options: BookingStatuses)
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PatchAsync<BookingDto>($"/api/bookings/{booking.Id}/", new
            {
                session = dialog.Int("session"), status = dialog.Values["status"]
            });
            await LoadBookingsAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task AddTicketAsync()
    {
        using var dialog = new EditDialog("Новый билет", new[]
        {
            new FieldSpec("booking", "Бронирование ID"), new FieldSpec("session", "Сеанс ID"),
            new FieldSpec("row", "Ряд", "1"), new FieldSpec("seat_number", "Место", "1"),
            new FieldSpec("price", "Цена", "300")
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PostAsync<TicketDto>("/api/tickets/", new
            {
                booking = dialog.Int("booking"), session = dialog.Int("session"),
                row = dialog.Int("row"), seat_number = dialog.Int("seat_number"), price = dialog.Money("price")
            });
            await LoadTicketsAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task EditTicketAsync()
    {
        var ticket = Selected<TicketDto>(_tickets);
        if (ticket == null) return;
        using var dialog = new EditDialog("Редактирование билета", new[]
        {
            new FieldSpec("booking", "Бронирование ID", ticket.Booking.ToString()),
            new FieldSpec("session", "Сеанс ID", ticket.Session.ToString()),
            new FieldSpec("row", "Ряд", ticket.Row.ToString()),
            new FieldSpec("seat_number", "Место", ticket.SeatNumber.ToString()),
            new FieldSpec("price", "Цена", ticket.Price.ToString(System.Globalization.CultureInfo.InvariantCulture))
        });
        if (dialog.ShowDialog() != DialogResult.OK) return;
        try
        {
            await _api.PutAsync<TicketDto>($"/api/tickets/{ticket.Id}/", new
            {
                booking = dialog.Int("booking"), session = dialog.Int("session"), row = dialog.Int("row"),
                seat_number = dialog.Int("seat_number"), price = dialog.Money("price")
            });
            await LoadTicketsAsync();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private async Task DeleteAsync(string path, DataGridView grid, Func<Task> reload)
    {
        if (grid.CurrentRow?.DataBoundItem == null) return;
        var id = grid.CurrentRow.Cells[0].Value;
        if (MessageBox.Show($"Удалить запись #{id}?", "Подтверждение", MessageBoxButtons.YesNo) != DialogResult.Yes) return;
        try
        {
            await _api.DeleteAsync($"{path}{id}/");
            await reload();
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private void ExportExcel()
    {
        var grid = _tabs.SelectedTab?.Controls.OfType<DataGridView>().FirstOrDefault();
        if (grid == null) return;
        using var dialog = new SaveFileDialog
        {
            Filter = "Книга Excel|*.xlsx",
            FileName = $"{_tabs.SelectedTab!.Text}_{DateTime.Now:yyyyMMdd}.xlsx"
        };
        if (dialog.ShowDialog() != DialogResult.OK) return;

        try
        {
            using var workbook = new XLWorkbook();
            var sheet = workbook.Worksheets.Add("Данные");
            for (var col = 0; col < grid.Columns.Count; col++)
            {
                sheet.Cell(1, col + 1).Value = grid.Columns[col].HeaderText;
            }
            sheet.Row(1).Style.Font.Bold = true;

            var rowIndex = 2;
            foreach (DataGridViewRow row in grid.Rows)
            {
                if (row.IsNewRow || !row.Visible) continue;
                for (var col = 0; col < grid.Columns.Count; col++)
                {
                    sheet.Cell(rowIndex, col + 1).Value = row.Cells[col].Value?.ToString() ?? "";
                }
                rowIndex++;
            }
            sheet.Columns().AdjustToContents();
            workbook.SaveAs(dialog.FileName);
            _status.Text = "Экспорт в Excel выполнен";
        }
        catch (Exception ex) { ShowError(ex); }
    }

    private static string? Blank(string value) => string.IsNullOrWhiteSpace(value) ? null : value.Trim();

    private static int? NullableInt(string value) => int.TryParse(value, out var result) ? result : null;

    private static bool Bool(EditDialog dialog, string key) =>
        dialog.Values.GetValueOrDefault(key)?.Equals("true", StringComparison.OrdinalIgnoreCase) == true;
}
