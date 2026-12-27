using System.Globalization;

namespace TaskManagerDesktop;

public enum FieldKind { Text, Combo, Date }

public record FieldSpec(
    string Key,
    string Label,
    string Value = "",
    bool ReadOnly = false,
    string[]? Options = null,
    FieldKind Kind = FieldKind.Text);

public sealed class EditDialog : Form
{
    private static readonly HashSet<string> RequiredKeys = new(StringComparer.OrdinalIgnoreCase)
    {
        "title", "name"
    };

    private static readonly HashSet<string> PositiveNumberKeys = new(StringComparer.OrdinalIgnoreCase)
    {
        "duration", "price", "row", "rows_count", "seats_per_row", "seat_number"
    };

    private static readonly Dictionary<string, string> Placeholders = new(StringComparer.OrdinalIgnoreCase)
    {
        ["title"] = "Например: Северное сияние",
        ["name"] = "Название",
        ["description"] = "Краткое описание",
        ["address"] = "ул. Ленина, 12",
        ["phone"] = "+7 (4712) 55-10-10",
        ["duration"] = "90",
        ["price"] = "350.00",
        ["row"] = "1",
        ["seat_number"] = "1",
        ["rows_count"] = "10",
        ["seats_per_row"] = "16"
    };

    private static readonly Dictionary<string, string> Hints = new(StringComparer.OrdinalIgnoreCase)
    {
        ["title"] = "Полное название фильма",
        ["name"] = "Название объекта",
        ["description"] = "Текст описания для карточки",
        ["duration"] = "Продолжительность в минутах",
        ["price"] = "Стоимость в рублях, например 350.00",
        ["premiere_date"] = "Дата и время в формате ГГГГ-ММ-ДДTЧЧ:ММ",
        ["starts_at"] = "Дата и время начала сеанса",
        ["row"] = "Номер ряда, начиная с 1",
        ["seat_number"] = "Номер места, начиная с 1",
        ["rows_count"] = "Количество рядов в зале",
        ["seats_per_row"] = "Количество мест в одном ряду",
        ["cinema"] = "Идентификатор кинотеатра",
        ["hall"] = "Идентификатор зала",
        ["movie"] = "Идентификатор фильма",
        ["genre"] = "Идентификатор жанра",
        ["booking"] = "Идентификатор бронирования",
        ["session"] = "Идентификатор сеанса",
        ["author"] = "Заполняется сервером автоматически",
        ["is_active"] = "Признак активности: true или false"
    };

    private readonly Dictionary<string, Control> _controls = new();
    private readonly ErrorProvider _errors = new() { BlinkStyle = ErrorBlinkStyle.NeverBlink };
    private readonly ToolTip _tips = new() { AutoPopDelay = 7000, InitialDelay = 400, ReshowDelay = 150 };

    public Dictionary<string, string> Values { get; } = new();

    public EditDialog(string title, IEnumerable<FieldSpec> fields)
    {
        var list = fields.ToList();
        Text = title;
        StartPosition = FormStartPosition.CenterParent;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MinimizeBox = false;
        MaximizeBox = false;
        ClientSize = new Size(480, 84 + list.Count * 38);

        var table = new TableLayoutPanel
        {
            Dock = DockStyle.Fill,
            ColumnCount = 2,
            RowCount = list.Count,
            Padding = new Padding(12)
        };
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 150));
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));

        for (var i = 0; i < list.Count; i++)
        {
            var field = list[i];
            var required = RequiredKeys.Contains(field.Key);
            table.Controls.Add(new Label
            {
                Text = required ? field.Label + " *" : field.Label,
                AutoSize = true,
                Padding = new Padding(0, 8, 0, 0),
                ForeColor = required ? Color.FromArgb(140, 30, 30) : SystemColors.ControlText
            }, 0, i);
            table.Controls.Add(CreateControl(field), 1, i);
        }

        var buttons = new FlowLayoutPanel
        {
            Dock = DockStyle.Bottom,
            FlowDirection = FlowDirection.RightToLeft,
            Height = 46,
            Padding = new Padding(12, 6, 12, 6)
        };
        var ok = new Button { Text = "OK", Width = 90, DialogResult = DialogResult.None };
        var cancel = new Button { Text = "Отмена", Width = 90, DialogResult = DialogResult.Cancel };
        ok.Click += (_, _) =>
        {
            if (!ValidateFields()) return;
            Collect();
            DialogResult = DialogResult.OK;
            Close();
        };
        buttons.Controls.Add(ok);
        buttons.Controls.Add(cancel);
        _tips.SetToolTip(ok, "Проверить и сохранить изменения");
        _tips.SetToolTip(cancel, "Закрыть без сохранения");
        AcceptButton = ok;
        CancelButton = cancel;

        Controls.Add(table);
        Controls.Add(buttons);
        _errors.ContainerControl = this;
    }

    private Control CreateControl(FieldSpec field)
    {
        Control input;
        if (field.Kind == FieldKind.Date)
        {
            var picker = new DateTimePicker
            {
                Dock = DockStyle.Fill,
                Format = DateTimePickerFormat.Custom,
                CustomFormat = "yyyy-MM-ddTHH:mm"
            };
            if (DateTime.TryParse(field.Value, CultureInfo.InvariantCulture, DateTimeStyles.None, out var value)
                && value >= picker.MinDate && value <= picker.MaxDate)
            {
                picker.Value = value;
            }
            input = picker;
        }
        else if (field.Options is { Length: > 0 })
        {
            var combo = new ComboBox { Dock = DockStyle.Fill, DropDownStyle = ComboBoxStyle.DropDownList };
            combo.Items.AddRange(field.Options);
            combo.SelectedItem = field.Value.Length > 0 ? field.Value : field.Options[0];
            _tips.SetToolTip(combo, "Выберите значение из списка");
            input = combo;
        }
        else
        {
            var text = new TextBox { Dock = DockStyle.Fill, Text = field.Value, ReadOnly = field.ReadOnly };
            if (field.ReadOnly)
            {
                text.BackColor = SystemColors.Control;
                text.TabStop = false;
            }
            else
            {
                if (Placeholders.TryGetValue(field.Key, out var placeholder))
                {
                    UiHints.SetPlaceholder(text, placeholder);
                }
                if (PositiveNumberKeys.Contains(field.Key))
                {
                    text.TextAlign = HorizontalAlignment.Right;
                }
                text.TextChanged += (_, _) => _errors.SetError(text, "");
            }
            input = text;
        }

        if (Hints.TryGetValue(field.Key, out var hint))
        {
            _tips.SetToolTip(input, hint);
        }
        _controls[field.Key] = input;
        return input;
    }

    private bool ValidateFields()
    {
        var valid = true;
        foreach (var (key, control) in _controls)
        {
            if (control is not TextBox text || text.ReadOnly) continue;

            if (RequiredKeys.Contains(key) && string.IsNullOrWhiteSpace(text.Text))
            {
                _errors.SetError(text, "Поле обязательно для заполнения");
                valid = false;
            }
            else if (PositiveNumberKeys.Contains(key))
            {
                var raw = text.Text.Trim().Replace(',', '.');
                var parsed = decimal.TryParse(raw, NumberStyles.Any, CultureInfo.InvariantCulture, out var number);
                if (!parsed || number <= 0)
                {
                    _errors.SetError(text, "Введите положительное число");
                    valid = false;
                }
                else
                {
                    _errors.SetError(text, "");
                }
            }
            else
            {
                _errors.SetError(text, "");
            }
        }

        if (!valid)
        {
            System.Media.SystemSounds.Beep.Play();
        }
        return valid;
    }

    private void Collect()
    {
        foreach (var (key, control) in _controls)
        {
            Values[key] = control switch
            {
                ComboBox combo => combo.Text,
                DateTimePicker picker => picker.Value.ToString("yyyy-MM-ddTHH:mm", CultureInfo.InvariantCulture),
                TextBox text => text.Text,
                _ => ""
            };
        }
    }

    public int Int(string key) => int.TryParse(Values.GetValueOrDefault(key), out var result) ? result : 0;

    public decimal Money(string key) => decimal.TryParse(
        Values.GetValueOrDefault(key)?.Replace(',', '.'),
        NumberStyles.Any,
        CultureInfo.InvariantCulture,
        out var result) ? result : 0m;
}
