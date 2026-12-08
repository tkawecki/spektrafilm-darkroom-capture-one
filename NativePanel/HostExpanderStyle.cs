#if CAPTURE_ONE_15
using System.Windows;
using System.Windows.Markup;

// Capture One 15.4 (Capture One 22) has no implicit Expander style (16.9 provides CaptureOneStyleExpander), so the
// panel's sections fell back to WPF's default look: a white circle button and dark header text on the dark panel.
// This is the panel's own minimal section style for that build only: a small chevron that turns when open, and the
// header in the panel's inherited text colour. The 16.9 builds keep Capture One's own style.
internal static class HostExpanderStyle
{
    private const string Xaml = """
        <Style xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
               xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
               TargetType="Expander">
          <!-- Without this the Windows theme style still sets a black Foreground; the panel's text colour is inherited. -->
          <Setter Property="OverridesDefaultStyle" Value="True"/>
          <Setter Property="Background" Value="Transparent"/>
          <Setter Property="Template">
            <Setter.Value>
              <ControlTemplate TargetType="Expander">
                <DockPanel>
                  <ToggleButton DockPanel.Dock="Top" Focusable="True" Cursor="Hand"
                                Foreground="{TemplateBinding Foreground}"
                                IsChecked="{Binding IsExpanded, RelativeSource={RelativeSource TemplatedParent}, Mode=TwoWay}">
                    <ToggleButton.Template>
                      <ControlTemplate TargetType="ToggleButton">
                        <Border x:Name="Row" Background="Transparent" Padding="0,4,0,4">
                          <StackPanel Orientation="Horizontal">
                            <Path x:Name="Chevron" Width="8" Height="8" Margin="2,0,7,0" VerticalAlignment="Center"
                                  Data="M 2 0 L 6 4 L 2 8" Stroke="{TemplateBinding Foreground}" StrokeThickness="1.5"
                                  RenderTransformOrigin="0.5,0.5">
                              <Path.RenderTransform>
                                <RotateTransform Angle="0"/>
                              </Path.RenderTransform>
                            </Path>
                            <ContentPresenter VerticalAlignment="Center" RecognizesAccessKey="False"
                                              Content="{Binding Header, RelativeSource={RelativeSource AncestorType=Expander}}"/>
                          </StackPanel>
                        </Border>
                        <ControlTemplate.Triggers>
                          <Trigger Property="IsChecked" Value="True">
                            <Setter TargetName="Chevron" Property="RenderTransform">
                              <Setter.Value>
                                <RotateTransform Angle="90"/>
                              </Setter.Value>
                            </Setter>
                          </Trigger>
                          <Trigger Property="IsMouseOver" Value="True">
                            <Setter TargetName="Row" Property="Background" Value="#14FFFFFF"/>
                          </Trigger>
                          <Trigger Property="IsKeyboardFocused" Value="True">
                            <Setter TargetName="Row" Property="Background" Value="#22FFFFFF"/>
                          </Trigger>
                        </ControlTemplate.Triggers>
                      </ControlTemplate>
                    </ToggleButton.Template>
                  </ToggleButton>
                  <ContentPresenter x:Name="Body" Visibility="Collapsed" Margin="{TemplateBinding Padding}"/>
                </DockPanel>
                <ControlTemplate.Triggers>
                  <Trigger Property="IsExpanded" Value="True">
                    <Setter TargetName="Body" Property="Visibility" Value="Visible"/>
                  </Trigger>
                  <Trigger Property="IsEnabled" Value="False">
                    <Setter Property="Opacity" Value="0.5"/>
                  </Trigger>
                </ControlTemplate.Triggers>
              </ControlTemplate>
            </Setter.Value>
          </Setter>
        </Style>
        """;

    internal static Style Create() => (Style)XamlReader.Parse(Xaml);
}
#endif
