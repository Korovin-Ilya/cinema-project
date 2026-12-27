using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;

namespace TaskManagerDesktop;

public sealed class ApiException : Exception
{
    public System.Net.HttpStatusCode? StatusCode { get; }

    public ApiException(string message, System.Net.HttpStatusCode? statusCode = null) : base(message)
    {
        StatusCode = statusCode;
    }
}

public sealed class ApiClient
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        PropertyNameCaseInsensitive = true,
        NumberHandling = System.Text.Json.Serialization.JsonNumberHandling.AllowReadingFromString
    };

    private readonly HttpClient _http;

    public string BaseUrl { get; }
    public string? Token { get; private set; }

    public ApiClient()
    {
        BaseUrl = ReadBaseUrl();
        _http = new HttpClient { BaseAddress = new Uri(BaseUrl) };
    }

    private static string ReadBaseUrl()
    {
        var path = Path.Combine(AppContext.BaseDirectory, "appsettings.json");
        if (File.Exists(path))
        {
            using var json = JsonDocument.Parse(File.ReadAllText(path));
            if (json.RootElement.TryGetProperty("ApiBaseUrl", out var value))
            {
                return value.GetString() ?? "http://127.0.0.1:8000/";
            }
        }
        return Environment.GetEnvironmentVariable("CINEMA_API_URL") ?? "http://127.0.0.1:8000/";
    }

    public async Task LoginAsync(string username, string password)
    {
        var result = await PostAsync<JsonElement>("/api/token/", new { username, password });
        Token = result.GetProperty("access").GetString();
        _http.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", Token);
    }

    private HttpRequestMessage Request(HttpMethod method, string path, object? body)
    {
        var request = new HttpRequestMessage(method, path);
        if (body != null)
        {
            request.Content = new StringContent(JsonSerializer.Serialize(body, JsonOptions),
                Encoding.UTF8, "application/json");
        }
        return request;
    }

    private async Task<T> SendAsync<T>(HttpRequestMessage request)
    {
        try
        {
            using var response = await _http.SendAsync(request);
            var text = await response.Content.ReadAsStringAsync();
            if (!response.IsSuccessStatusCode)
            {
                throw new ApiException(ExtractError(text, response.StatusCode), response.StatusCode);
            }
            if (typeof(T) == typeof(string)) return (T)(object)text;
            if (string.IsNullOrWhiteSpace(text)) return default!;
            return JsonSerializer.Deserialize<T>(text, JsonOptions)!;
        }
        catch (ApiException) { throw; }
        catch (Exception ex) when (ex is HttpRequestException or TaskCanceledException)
        {
            throw new ApiException("Нет связи с сервером: " + ex.Message, null);
        }
    }

    private static string ExtractError(string text, System.Net.HttpStatusCode code)
    {
        try
        {
            using var json = JsonDocument.Parse(text);
            var root = json.RootElement;
            if (root.ValueKind == JsonValueKind.Object)
            {
                foreach (var property in root.EnumerateObject())
                {
                    var value = property.Value.ValueKind == JsonValueKind.Array && property.Value.GetArrayLength() > 0
                        ? property.Value[0].ToString()
                        : property.Value.ToString();
                    if (!string.IsNullOrWhiteSpace(value) && value != "[]") return $"{property.Name}: {value}";
                }
            }
        }
        catch (JsonException) { /* fall through to raw text */ }
        return $"Ошибка сервера {(int)code}: {text}";
    }

    public Task<T> GetAsync<T>(string path) => SendAsync<T>(Request(HttpMethod.Get, path, null));

    public Task<T> PostAsync<T>(string path, object body) => SendAsync<T>(Request(HttpMethod.Post, path, body));

    public Task<T> PutAsync<T>(string path, object body) => SendAsync<T>(Request(HttpMethod.Put, path, body));

    public Task<T> PatchAsync<T>(string path, object body) => SendAsync<T>(Request(new HttpMethod("PATCH"), path, body));

    public async Task DeleteAsync(string path)
    {
        using var request = Request(HttpMethod.Delete, path, null);
        using var response = await _http.SendAsync(request);
        if (!response.IsSuccessStatusCode)
        {
            var text = await response.Content.ReadAsStringAsync();
            throw new ApiException(ExtractError(text, response.StatusCode), response.StatusCode);
        }
    }
}
