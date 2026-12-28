using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;

namespace TaskManagerDesktop;

public sealed class ApiException : Exception
{
    public HttpStatusCode? StatusCode { get; }

    public ApiException(string message, HttpStatusCode? statusCode = null) : base(message)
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
    private readonly SemaphoreSlim _refreshLock = new(1, 1);
    private string? _refreshToken;

    public string BaseUrl { get; }
    public string? Token { get; private set; }

    public ApiClient()
    {
        BaseUrl = ReadBaseUrl();
        _http = new HttpClient { BaseAddress = new Uri(BaseUrl) };
    }

    private static string ReadBaseUrl()
    {
        // An explicit environment variable wins over the bundled appsettings.json.
        var environmentUrl = Environment.GetEnvironmentVariable("CINEMA_API_URL");
        if (!string.IsNullOrWhiteSpace(environmentUrl))
        {
            return environmentUrl.Trim();
        }

        var path = Path.Combine(AppContext.BaseDirectory, "appsettings.json");
        if (File.Exists(path))
        {
            using var json = JsonDocument.Parse(File.ReadAllText(path));
            if (json.RootElement.TryGetProperty("ApiBaseUrl", out var value))
            {
                var configured = value.GetString();
                if (!string.IsNullOrWhiteSpace(configured)) return configured.Trim();
            }
        }
        return "http://127.0.0.1:8000/";
    }

    public async Task LoginAsync(string username, string password)
    {
        var result = await SendCoreAsync<JsonElement>(
            () => Request(HttpMethod.Post, "/api/token/", new { username, password }),
            allowRefresh: false);
        Token = result.GetProperty("access").GetString();
        _refreshToken = result.TryGetProperty("refresh", out var refresh)
            ? refresh.GetString()
            : null;
    }

    private static HttpRequestMessage Request(HttpMethod method, string path, object? body)
    {
        var request = new HttpRequestMessage(method, path);
        if (body != null)
        {
            request.Content = new StringContent(JsonSerializer.Serialize(body, JsonOptions),
                Encoding.UTF8, "application/json");
        }
        return request;
    }

    private void ApplyAuth(HttpRequestMessage request, string? token)
    {
        if (!string.IsNullOrEmpty(token))
        {
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        }
    }

    private async Task<HttpResponseMessage> SendSingleAsync(Func<HttpRequestMessage> requestFactory)
    {
        using var request = requestFactory();
        ApplyAuth(request, Token);
        return await _http.SendAsync(request);
    }

    private async Task<HttpResponseMessage> SendWithRefreshAsync(Func<HttpRequestMessage> requestFactory)
    {
        var tokenUsed = Token;
        HttpResponseMessage response;
        using (var request = requestFactory())
        {
            ApplyAuth(request, tokenUsed);
            response = await _http.SendAsync(request);
        }

        if (response.StatusCode != HttpStatusCode.Unauthorized || string.IsNullOrEmpty(_refreshToken))
        {
            return response;
        }

        bool refreshed;
        try
        {
            refreshed = await RefreshTokenAsync(tokenUsed);
        }
        catch
        {
            response.Dispose();
            throw;
        }

        if (!refreshed)
        {
            response.Dispose();
            throw new ApiException("Сессия истекла. Войдите снова.", HttpStatusCode.Unauthorized);
        }

        response.Dispose();
        return await SendSingleAsync(requestFactory);
    }

    private async Task<bool> RefreshTokenAsync(string? failedToken)
    {
        await _refreshLock.WaitAsync();
        try
        {
            // Another request may have refreshed the token while this one was waiting.
            if (!string.IsNullOrEmpty(Token) && Token != failedToken)
            {
                return true;
            }
            if (string.IsNullOrEmpty(_refreshToken))
            {
                return false;
            }

            using var request = new HttpRequestMessage(HttpMethod.Post, "/api/token/refresh/")
            {
                Content = new StringContent(
                    JsonSerializer.Serialize(new { refresh = _refreshToken }, JsonOptions),
                    Encoding.UTF8, "application/json")
            };
            using var response = await _http.SendAsync(request);
            var text = await response.Content.ReadAsStringAsync();
            if (!response.IsSuccessStatusCode)
            {
                if (response.StatusCode is HttpStatusCode.BadRequest
                    or HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden)
                {
                    Token = null;
                    _refreshToken = null;
                    return false;
                }
                throw new ApiException(ExtractError(text, response.StatusCode), response.StatusCode);
            }

            using var json = JsonDocument.Parse(text);
            var root = json.RootElement;
            if (!root.TryGetProperty("access", out var accessElement))
            {
                Token = null;
                _refreshToken = null;
                return false;
            }
            var access = accessElement.GetString();
            if (string.IsNullOrEmpty(access))
            {
                Token = null;
                _refreshToken = null;
                return false;
            }
            Token = access;
            if (root.TryGetProperty("refresh", out var refreshElement)
                && refreshElement.ValueKind == JsonValueKind.String)
            {
                var newRefresh = refreshElement.GetString();
                if (!string.IsNullOrEmpty(newRefresh)) _refreshToken = newRefresh;
            }
            return true;
        }
        finally
        {
            _refreshLock.Release();
        }
    }

    private async Task<T> SendCoreAsync<T>(Func<HttpRequestMessage> requestFactory, bool allowRefresh)
    {
        try
        {
            using var response = allowRefresh
                ? await SendWithRefreshAsync(requestFactory)
                : await SendSingleAsync(requestFactory);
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

    private static string ExtractError(string text, HttpStatusCode code)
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

    public Task<T> GetAsync<T>(string path) =>
        SendCoreAsync<T>(() => Request(HttpMethod.Get, path, null), allowRefresh: true);

    public Task<T> PostAsync<T>(string path, object body) =>
        SendCoreAsync<T>(() => Request(HttpMethod.Post, path, body), allowRefresh: true);

    public Task<T> PutAsync<T>(string path, object body) =>
        SendCoreAsync<T>(() => Request(HttpMethod.Put, path, body), allowRefresh: true);

    public Task<T> PatchAsync<T>(string path, object body) =>
        SendCoreAsync<T>(() => Request(new HttpMethod("PATCH"), path, body), allowRefresh: true);

    public async Task DeleteAsync(string path)
    {
        await SendCoreAsync<string>(
            () => Request(HttpMethod.Delete, path, null),
            allowRefresh: true);
    }
}
