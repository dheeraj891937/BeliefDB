(define (domain crane-blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table)
  (:predicates
    (clear ?b - block)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
    (top-free ?b - block) ; nothing is on this block
    (available-for-pickup ?b - block) ; block is clear AND supported
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (ontable ?b ?t)
      (top-free ?b) ; must have nothing on top
      (available-for-pickup ?b) ; must be both top-free and supported
      (or (not (heavy ?b)) (heavy-capable ?c))
    )
    :effect (and
      (not (ontable ?b ?t))
      (not (available-for-pickup ?b))
      (not (top-free ?b)) ; block is no longer 'top-free' if it's held
      (not (handempty ?c))
      (holding ?c ?b)
    )
  )

  (:action pick-up-from-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (handempty ?c)
      (on ?b1 ?b2)
      (top-free ?b1)
      (available-for-pickup ?b1)
      (or (not (heavy ?b1)) (heavy-capable ?c))
    )
    :effect (and
      (not (on ?b1 ?b2))
      (not (available-for-pickup ?b1))
      (not (top-free ?b1))
      (top-free ?b2) ; b2 is now top-free
      (not (handempty ?c))
      (holding ?c ?b1)
    )
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (holding ?c ?b)
      (not (table-full ?t))
    )
    :effect (and
      (not (holding ?c ?b))
      (handempty ?c)
      (ontable ?b ?t)
      (top-free ?b) ; block becomes top-free
      (available-for-pickup ?b)
    )
  )

  (:action put-down-on-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (holding ?c ?b1)
      (top-free ?b2) ; requires target block to be free
    )
    :effect (and
      (not (holding ?c ?b1))
      (handempty ?c)
      (on ?b1 ?b2)
      (not (top-free ?b2)) ; b2 is no longer top-free
      (top-free ?b1) ; b1 is top-free
      (available-for-pickup ?b1)
    )
  )
)
