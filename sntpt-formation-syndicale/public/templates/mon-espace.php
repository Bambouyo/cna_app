<?php
/**
 * Template : espace personnel de l'adhérent (formations suivies + progression).
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

if ( ! is_user_logged_in() ) {
	?>
	<div class="sntpt-mon-espace sntpt-alerte">
		<p><?php esc_html_e( 'Connectez-vous pour accéder à votre espace de formation.', 'sntpt-formation' ); ?></p>
		<a class="sntpt-btn sntpt-btn--principal" href="<?php echo esc_url( wp_login_url( get_permalink() ) ); ?>"><?php esc_html_e( 'Se connecter', 'sntpt-formation' ); ?></a>
	</div>
	<?php
	return;
}

$user_id    = get_current_user_id();
$formations = SNTPT_Inscription::get_formations_utilisateur( $user_id );
$numero_adherent = SNTPT_Adherent::get_numero_adherent( $user_id );
?>
<div class="sntpt-mon-espace">
	<h2><?php printf( esc_html__( 'Bonjour %s 👋', 'sntpt-formation' ), esc_html( wp_get_current_user()->display_name ) ); ?></h2>
	<?php if ( $numero_adherent ) : ?>
		<p class="sntpt-mon-espace__numero"><?php esc_html_e( 'N° adhérent :', 'sntpt-formation' ); ?> <?php echo esc_html( $numero_adherent ); ?></p>
	<?php endif; ?>

	<?php if ( ! SNTPT_Adherent::is_adherent_actif( $user_id ) ) : ?>
		<p class="sntpt-alerte"><?php esc_html_e( 'Votre cotisation n\'est pas encore confirmée à jour. Certaines formations peuvent être inaccessibles.', 'sntpt-formation' ); ?></p>
	<?php endif; ?>

	<?php if ( empty( $formations ) ) : ?>
		<p><?php esc_html_e( 'Vous n\'êtes inscrit à aucune formation pour le moment.', 'sntpt-formation' ); ?></p>
	<?php else : ?>
		<div class="sntpt-grille-formations">
			<?php foreach ( $formations as $formation ) :
				$pourcentage = SNTPT_Helpers::pourcentage_progression( $user_id, $formation->ID );
				$complete    = SNTPT_Helpers::formation_completee( $user_id, $formation->ID );
				?>
				<a class="sntpt-carte-formation" href="<?php echo esc_url( get_permalink( $formation ) ); ?>">
					<div class="sntpt-carte-formation__image">
						<?php if ( has_post_thumbnail( $formation ) ) : ?>
							<?php echo get_the_post_thumbnail( $formation, 'medium' ); ?>
						<?php else : ?>
							<div class="sntpt-carte-formation__image-placeholder"><span class="dashicons dashicons-welcome-learn-more"></span></div>
						<?php endif; ?>
					</div>
					<div class="sntpt-carte-formation__contenu">
						<h3><?php echo esc_html( get_the_title( $formation ) ); ?></h3>
						<div class="sntpt-barre-progression">
							<div class="sntpt-barre-progression__remplissage" style="width: <?php echo esc_attr( $pourcentage ); ?>%;"></div>
						</div>
						<p><?php echo esc_html( $pourcentage ); ?>% <?php esc_html_e( 'complété', 'sntpt-formation' ); ?><?php echo $complete ? ' 🎓' : ''; ?></p>
					</div>
				</a>
			<?php endforeach; ?>
		</div>
	<?php endif; ?>
</div>
