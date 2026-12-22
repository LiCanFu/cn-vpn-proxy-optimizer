#!/usr/bin/env ruby
# Clash Verge 服务模式。订阅内容仅在私有临时目录中存在。
require 'yaml'
require 'json'
require 'tmpdir'
require 'net/http'
require 'uri'

def controller(socket, method, path)
  body = IO.popen(['curl', '-q', '-fs', '--max-time', '60', '--unix-socket', socket,
                   '-X', method, "http://localhost/providers/proxies#{path}"], &:read)
  raise '控制器请求失败' unless $?.success?
  JSON.parse(body) if method == 'GET'
end

def snapshot(spec, live, rows)
  prefix = (spec['override'] || {})['additional-prefix'].to_s
  names = live.fetch('proxies').map { |v| v.fetch('name') }
  raise '节点为空' if names.empty?
  selected = rows.select { |row| names.include?(prefix + row.fetch('name')) }
  raise '节点不一致' unless selected.map { |r| prefix + r['name'] }.sort == names.sort
  selected
end

def download(url)
  uri = URI(url)
  raise '需要 HTTPS' unless uri.is_a?(URI::HTTPS)
  response = Net::HTTP.start(uri.host, uri.port, nil, use_ssl: true,
                            open_timeout: 15, read_timeout: 45) do |http|
    http.get(uri.request_uri, 'User-Agent' => 'clash.meta', 'Cache-Control' => 'no-cache')
  end
  raise '订阅下载失败' unless response.code == '200'
  YAML.safe_load(response.body.force_encoding('UTF-8')).fetch('proxies')
end

def run(config, socket, *names)
  specs = YAML.safe_load(File.read(config)).fetch('proxy-providers')
  names = specs.keys if names.empty?
  raise '必须覆盖全部订阅' unless names.sort == specs.keys.sort && !names.empty?
  Dir.mktmpdir('fresh-audit-') do |dir|
    paths = names.each_with_index.map do |name, i|
      spec = specs.fetch(name)
      raise '仅支持 HTTP provider' unless spec['type'] == 'http'
      path = '/' + URI.encode_www_form_component(name).gsub('+', '%20')
      controller(socket, 'PUT', path)
      live = controller(socket, 'GET', path)
      rows = snapshot(spec, live, download(spec.fetch('url')))
      warn "Sub#{i+1} #{name} 已刷新并核对 #{rows.size} 个节点"
      file = File.join(dir, "Sub#{i+1}.yaml")
      File.write(file, JSON.generate('proxies' => rows))
      file
    end
    system('python3', File.join(__dir__, 'verify_ai_nodes.py'), '--data-dir',
           File.dirname(config), '--rounds', '5', '--profiles', *paths) or abort '检测失败'
  end
end

if $PROGRAM_NAME == __FILE__
  begin
    run(*ARGV)
  rescue StandardError => e
    abort "订阅刷新或校验失败（#{e.class}），未使用旧缓存。请检查控制器、订阅和节点一致性。"
  end
end
