require 'yaml'
require 'uri'
settings = YAML.safe_load(File.read('_config.yml'), aliases: true).fetch('learning_feedback')
endpoint = settings.fetch('endpoint')
key = settings.fetch('publishable_key')
unless endpoint == '' && key == ''
  begin
    url = URI.parse(endpoint)
    valid = url.scheme == 'https' && url.host.match?(/\A[a-z0-9]+\.supabase\.co\z/) &&
      url.port == 443 && url.userinfo.nil? && url.query.nil? && url.fragment.nil? &&
      url.path == '/rest/v1/rpc/qt_submit_learning_feedback' &&
      key.match?(/\Asb_publishable_[A-Za-z0-9_-]+\z/)
  rescue
    valid = false
  end
  abort 'Invalid feedback config: only a verified HTTPS RPC and browser-publishable key are allowed.' unless valid
end
puts 'Feedback configuration shape is valid.'
