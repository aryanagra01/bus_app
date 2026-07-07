interface FavoriteButtonProps {
  stopCode: string
  favorited: boolean
  disabled?: boolean
  onToggle: () => void
}

export function FavoriteButton({
  stopCode,
  favorited,
  disabled = false,
  onToggle,
}: FavoriteButtonProps) {
  return (
    <button
      type="button"
      className={favorited ? 'favorite active' : 'favorite'}
      onClick={onToggle}
      disabled={disabled}
      aria-label={favorited ? `Remove ${stopCode} from favorites` : `Save ${stopCode} as favorite`}
    >
      {favorited ? '★ Saved' : '☆ Save favorite'}
    </button>
  )
}
