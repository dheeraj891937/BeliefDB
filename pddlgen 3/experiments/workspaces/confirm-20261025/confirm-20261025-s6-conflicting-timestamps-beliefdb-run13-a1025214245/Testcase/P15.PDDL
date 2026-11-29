(define (problem p15)
  (:domain blocks-complex)

  (:objects
    c1 c2 - crane
    t1 - table
    a b c d e f g - block
  )

  (:init
    ;; Cranes
    (handempty c1)
    (handempty c2)
    (heavy-capable c2)

    ;; Heavy block
    (heavy d)

    ;; Left tower
    (on a b)
    (on b c)
    (on c d)
    (ontable d t1)
    (clear a)

    ;; Right tower
    (on e f)
    (ontable f t1)
    (clear e)

    ;; Independent block
    (ontable g t1)
    (clear g)
  )

  (:goal
    (and
      (on d f)
      (on f d)
      (on a g)
    )
  )
)