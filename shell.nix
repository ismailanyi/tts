{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
    buildInputs = with pkgs; [
        python3
        python3Packages.pip
        python3Packages.virtualenv
        ffmpeg_7-full
    ];

    shellHook = ''
        # Create a virtual env if it doesnt exist

        if [ ! -d .venv ]; then
            echo "Creating virtual environment..."
            python -m venv .venv
        fi

        # Activate it automatically
        source venv/bin/activate

        # Install the specific python tools we need
        echo "Installing Python libraries..."
        pip install edge-tts pydub pysrt

        echo "Environment is ready!" 
    '';
}