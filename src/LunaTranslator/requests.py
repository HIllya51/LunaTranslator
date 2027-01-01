import json, base64, re, string, random, codecs
from urllib.parse import urlencode, urlsplit, quote, parse_qsl, urlunparse, urlparse
from typing import Generator
from functools import partial
from myutils.config import globalconfig
from network.structures import CaseInsensitiveDict

default_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.7559.133 Safari/537.36"

default_timeout = 10


class exceptions:
    class RequestException(Exception):
        def __init__(self, *args):
            super().__init__(*args)
            self.proxy: str = None

    class Timeout(RequestException):
        pass

    class HTTPError(RequestException):
        pass


CONTENT_CHUNK_SIZE = 10 * 1024
ITER_CHUNK_SIZE = 512


class Response:
    def __init__(self, stream):
        self.headers = CaseInsensitiveDict()
        self.stream = stream
        self.url = ""
        self.cookies = {}
        self.status_code = 0
        self.reason = ""
        self.__content = b""
        self.iter_once = True
        self.stream_X = False

    @property
    def content(self):
        if self.stream:
            if not self.stream_X:
                self.__content = b"".join(self.iter_content(CONTENT_CHUNK_SIZE))
                self.stream_X = True
            return self.__content
        else:
            return self.__content

    @content.setter
    def content(self, c):
        if self.stream:
            raise exceptions.RequestException()
        self.__content = c

    @property
    def text(self):
        try:
            return self.content.decode(self.charset)
        except:
            raise exceptions.RequestException(
                "unenable to decode with {}".format(self.charset)
            )

    @property
    def charset(self):
        content_type = self.headers.get("Content-Type", "")
        m = re.search(r"charset=([\w-]+)", content_type)
        charset = m.group(1) if m else "utf-8"
        return charset

    def json(self) -> "dict|list|str":
        return json.loads(self.text)

    def stream_decode_response_unicode(self, iterator):

        decoder = codecs.getincrementaldecoder(self.charset)(errors="replace")
        for chunk in iterator:
            rv = decoder.decode(chunk)
            if rv:
                yield rv
        rv = decoder.decode(b"", final=True)
        if rv:
            yield rv

    def iter_content(self, chunk_size=1, decode_unicode=False):
        if not self.stream:
            raise exceptions.RequestException()

        if not self.iter_once:
            raise exceptions.RequestException()
        self.iter_once = False

        def __generate():
            for chunk in self.iter_content_impl(chunk_size):
                yield chunk

        stream_chunks = __generate()

        chunks = stream_chunks

        if decode_unicode:
            chunks = self.stream_decode_response_unicode(chunks)

        return chunks

    def iter_content_impl(self, chunk_size=1) -> "Generator[bytes]":
        pass

    def iter_lines(
        self, chunk_size=ITER_CHUNK_SIZE, decode_unicode=False, delimiter=None
    ):
        pending = None
        size = 0
        for chunk in self.iter_content(
            chunk_size=chunk_size, decode_unicode=decode_unicode
        ):
            size += len(chunk)
            if pending is not None:
                chunk = pending + chunk

            if delimiter:
                lines = chunk.split(delimiter)
            else:
                lines = chunk.splitlines()

            if lines and lines[-1] and chunk and lines[-1][-1] == chunk[-1]:
                pending = lines.pop()
            else:
                pending = None

            yield from lines

        if pending is not None:
            yield pending

    def raise_for_status(self):
        which = None
        if 400 <= self.status_code < 500:
            which = "Client"
        elif 500 <= self.status_code < 600:
            which = "Server"
        if which:
            http_error_msg = "{code} {which} Error: {text} for url: {url}".format(
                code=self.status_code, which=which, text=self.reason, url=self.url
            )
            raise exceptions.HTTPError(http_error_msg)


class Requester_common:
    default_UA = default_UA

    def request_impl(
        self,
        method,
        scheme,
        server,
        port,
        param,
        url,
        headers,
        cookies,
        databytes,
        proxy,
        stream,
        verify,
        timeout,
        allow_redirects,
    ) -> Response: ...

    def _parseheader(self, headers: CaseInsensitiveDict, cookies: dict):
        _x = []
        if headers is None:
            headers = {}
        if cookies:
            cookie = self._parsecookie(cookies)
            headers.update({"Cookie": cookie})
        for k in sorted(headers.keys()):
            _x.append("{}: {}".format(k, headers[k]))
        return _x

    def _parsecookie(self, cookie: dict):
        _c = []
        for k, v in cookie.items():
            _c.append("{}={}".format(k, v))
        return "; ".join(_c)

    def _parsecookiestring(self, cookiestr: str):
        if not cookiestr:
            return {}
        cookies = cookiestr.split("; ")
        cookie = {}
        for _c in cookies:
            _idx = _c.find("=")
            if _idx == -1:
                continue
            cookie[_c[:_idx]] = _c[_idx + 1 :]
        return cookie

    def _parseheader2dict(self, headerstr: str):
        header = CaseInsensitiveDict()
        cookie = {}
        lines = headerstr.split("\r\n")
        reason = " ".join(lines[0].split(" ")[2:])
        for line in lines[1:]:
            idx = line.find(": ")
            if idx == -1:
                continue
            if line[:idx].lower() == "set-cookie":
                cookie.update(self._parsecookiestring(line[idx + 2 :]))
            else:
                header[line[:idx]] = line[idx + 2 :]
        return CaseInsensitiveDict(header), cookie, reason


class _Functions:

    @staticmethod
    def _encode_params(data: "str | bytes | dict"):
        if isinstance(data, (str, bytes)):
            return data
        elif hasattr(data, "read"):
            return data
        elif hasattr(data, "__iter__"):
            result = []
            for k, vs in list(data.items()):
                if isinstance(vs, (str, bytes)) or not hasattr(vs, "__iter__"):
                    vs = [vs]
                for v in vs:
                    if v is not None:
                        result.append(
                            (
                                k.encode("utf-8") if isinstance(k, str) else k,
                                v.encode("utf-8") if isinstance(v, str) else v,
                            )
                        )
            return urlencode(result, doseq=True)
        else:
            return data

    @staticmethod
    def _parseurl(url: str, param):
        url = url.lstrip()
        try:
            parts = urlsplit(url)
            host = parts.hostname
            port = parts.port
        except ValueError:
            raise exceptions.RequestException("invalid url " + url)
        scheme, path, query, frag = parts.scheme, parts.path, parts.query, parts.fragment
        path = quote(path, safe=":/=%")
        if scheme not in ["https", "http"]:
            raise exceptions.RequestException(
                "unknown scheme {} for invalid url {}".format(scheme, url)
            )
        original_host = parts.netloc
        if not host:
            raise exceptions.RequestException("invalid url " + url)
        # WinHttpConnect requires bracketed IPv6 literals.
        server = f"[{host}]" if ":" in host else host
        if port is None:
            port = 443 if scheme == "https" else 80
        query = urlencode(parse_qsl(query, keep_blank_values=True), doseq=True)
        if param:
            param = _Functions._encode_params(param)
            query += ("&" if query else "") + param

        if query:
            path += "?" + query
        if frag:
            path += "#" + frag
        url = scheme + "://" + original_host + path
        return scheme, server, port, path, url

    @staticmethod
    def _parsejson(_json):
        databytes = json.dumps(_json).encode("utf8")
        contenttype = "application/json"
        return contenttype, databytes

    @staticmethod
    def _parsedata(data):
        contenttype = None
        databytes = _Functions._encode_params(data)
        if isinstance(databytes, str):
            databytes = (databytes).encode("utf8")
        if isinstance(data, (str, bytes)):
            pass
        else:
            contenttype = "application/x-www-form-urlencoded; charset=utf-8"
        return contenttype, databytes

    @staticmethod
    def _parsefilesasmultipart(files: "dict[str, object]", header: "dict[str, str]"):
        def generate_random_string(length=16):
            characters = string.ascii_letters + string.digits
            return "".join(random.choices(characters, k=length))

        _ct = header.get("Content-Type", None)
        _ct_start = "multipart/form-data; boundary="
        if _ct and _ct.lower().startswith(_ct_start):
            boundary = _ct[len(_ct_start) :]
        else:
            boundary = "----WebKitFormBoundary" + generate_random_string()
            _ct = _ct_start + boundary
        boundary = boundary.encode()
        items = []
        for name, data in files.items():
            items.append(b"--" + boundary)
            disposition = b'Content-Disposition: form-data; name="'
            disposition += name.encode("utf8")
            disposition += b'"'
            if isinstance(data, (tuple, list)):
                if len(data) == 3:
                    filename, data, type_ = data
                elif len(data) == 2:
                    filename, data = data
                    type_: str = None
            else:
                filename: str = None
                type_: str = None
            if filename:
                disposition += b'; filename="'
                disposition += filename.encode("utf8")
                disposition += b'"'
            items.append(disposition)
            if type_:
                Type = b"Content-Type: "
                Type += type_.encode("utf8")
                items.append(Type)
            items.append(b"")
            if isinstance(data, str):
                data = data.encode("utf8")
            items.append(data)
        items.append(b"--" + boundary + b"--")
        return _ct, b"".join(_ + b"\r\n" for _ in items)


class Session:
    def __init__(self):

        self.cookies = {}
        self._requester = None
        self._libidx = -1

        self.headers = CaseInsensitiveDict(
            {
                "Accept": "*/*",
                "Connection": "keep-alive",
            }
        )
        self.requester_idx = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def _loadwitch(self, idx):
        if self._libidx == idx:
            return self._requester
        if idx == 1:
            from network.client.libcurl.requester import Requester
        elif idx == 0:
            from network.client.winhttp.requester import Requester
        self._requester = Requester()
        self._libidx = idx
        self.headers.update({"User-Agent": self._requester.default_UA})
        return self._requester

    @property
    def requester(self) -> Requester_common:
        if self.requester_idx is None:
            idx = globalconfig["network"]
        else:
            idx = self.requester_idx
        return self._loadwitch(idx)

    def __parseurl_0000(self, url: str):
        parsed = urlparse(url)
        if parsed.hostname == "0.0.0.0":
            new_netloc = parsed.netloc.replace("0.0.0.0", "127.0.0.1", 1)
            parsed = parsed._replace(netloc=new_netloc)
            return urlunparse(parsed)
        return url

    def request(
        self,
        method: str,
        url: str,
        params=None,
        data=None,
        headers: "dict[str, str]" = None,
        proxies: "dict[str, str]" = None,
        json=None,
        cookies=None,
        files=None,
        auth: "tuple[str, str]" = None,
        timeout=default_timeout,
        allow_redirects=True,
        hooks=None,
        stream=None,
        verify=True,
        cert=None,
    ):
        requester_ = self.requester

        _h = self.headers.copy()
        if headers:
            _h.update(headers)
            self.cookies.update(requester_._parsecookiestring(_h.get("cookie", "")))
        if cookies:
            self.cookies.update(cookies)
        headers = _h

        if auth and isinstance(auth, tuple) and len(auth) == 2:
            headers["Authorization"] = (
                "Basic "
                + (
                    base64.b64encode(
                        b":".join((auth[0].encode("latin1"), auth[1].encode("latin1")))
                    ).strip()
                ).decode()
            )
        url = self.__parseurl_0000(url)
        scheme, server, port, param, url = _Functions._parseurl(url, params)

        if server in ("127.0.0.1", "localhost"):
            # libcurl在本地地址走代理时有时会谜之502
            proxies = None
        databytes = b""
        contenttype = None
        if files:
            contenttype, databytes = _Functions._parsefilesasmultipart(files, headers)
        elif data:
            contenttype, databytes = _Functions._parsedata(data)
        elif json:
            contenttype, databytes = _Functions._parsejson(json)
        if len(databytes):
            headers["Content-Length"] = str(len(databytes))
        if contenttype and ("Content-Type" not in headers):
            headers["Content-Type"] = contenttype
        proxy = proxies.get(scheme, None) if proxies else None
        proxy = None if proxy == "" else proxy
        if timeout:
            if isinstance(timeout, (float, int)):
                timeout = (int(timeout * 1000), 0)  # convert to milliseconds
            else:
                try:
                    timeout = [int(_ * 1000) for _ in timeout[:2]]
                except:
                    print("Error invalid timeout", timeout)
                    timeout = [0, 0]
                timeout.append(0)
                timeout = timeout[:2]
        else:
            timeout = (0, 0)
        try:
            response = requester_.request_impl(
                method.upper(),
                scheme,
                server,
                port,
                param,
                url,
                headers,
                self.cookies,
                databytes,
                proxy,
                stream,
                verify,
                timeout,
                allow_redirects,
            )
        except exceptions.RequestException as e:
            e.proxy = proxy
            raise e

        self.cookies.update(response.cookies)
        response.cookies.update(self.cookies)
        return response

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def options(self, url, **kwargs):
        return self.request("OPTIONS", url, **kwargs)

    def patch(self, url, **kwargs):
        return self.request("PATCH", url, **kwargs)

    def delete(self, url, **kwargs):
        return self.request("DELETE", url, **kwargs)

    def head(self, url, **kwargs):
        return self.request("HEAD", url, **kwargs)


def request(method, url, **kwargs):
    with Session() as session:
        return session.request(method=method, url=url, **kwargs)


def session():
    with Session() as session:
        return session


get = partial(request, "GET")
post = partial(request, "POST")
options = partial(request, "OPTIONS")
patch = partial(request, "PATCH")
delete = partial(request, "DELETE")
head = partial(request, "HEAD")
